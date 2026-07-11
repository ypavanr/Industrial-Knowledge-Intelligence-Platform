"""RabbitMQ publish/consume helpers shared across all services.

Topology
--------
- A single durable topic exchange (`EXCHANGE`) carries all pipeline events.
  Routing keys are the event names themselves (e.g. "document.uploaded").
- Each consuming service owns one durable queue bound to the routing keys it
  cares about. New workers (chunking, embeddings, ...) can bind their own
  queue to an existing routing key later without touching the publisher.
- Failed messages get retried with exponential backoff via a per-queue
  `<queue>.retry` queue (dead-letters back into the main queue once its
  per-message TTL expires). After `max_retries`, the message is published to
  `<queue>.dlq` instead of being silently dropped.

Note: RabbitMQ only expires messages from the head of a queue, so per-message
TTL on the retry queue is an approximation of true delayed-retry under mixed
backoff windows. Acceptable for Phase 1 volumes; swap in the
`rabbitmq_delayed_message_exchange` plugin later if precise scheduling matters.
"""
import json
import time
from collections.abc import Callable
from typing import Any

import httpx
import pika
from pika.adapters.blocking_connection import BlockingChannel
from pydantic import BaseModel

from shared.config import get_settings
from shared.logging import get_logger

logger = get_logger(__name__)

EXCHANGE = "documents.events"
RETRY_BASE_DELAY_MS = 5_000  # 5s, 10s, 20s, ...


def get_connection() -> pika.BlockingConnection:
    settings = get_settings()
    credentials = pika.PlainCredentials(settings.rabbitmq_user, settings.rabbitmq_password)
    params = pika.ConnectionParameters(
        host=settings.rabbitmq_host,
        port=settings.rabbitmq_port,
        virtual_host=settings.rabbitmq_vhost,
        credentials=credentials,
        heartbeat=30,
        blocked_connection_timeout=30,
    )
    return pika.BlockingConnection(params)


def _declare_exchange(channel: BlockingChannel) -> None:
    channel.exchange_declare(exchange=EXCHANGE, exchange_type="topic", durable=True)


def publish_event(routing_key: str, payload: BaseModel | dict[str, Any], headers: dict | None = None) -> None:
    """Publish a pipeline event. Opens a short-lived connection (safe from any process/thread)."""
    body = payload.model_dump_json() if isinstance(payload, BaseModel) else json.dumps(payload, default=str)
    connection = get_connection()
    try:
        channel = connection.channel()
        _declare_exchange(channel)
        channel.basic_publish(
            exchange=EXCHANGE,
            routing_key=routing_key,
            body=body.encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
                headers=headers or {},
            ),
        )
        logger.info("event.published", routing_key=routing_key)
    finally:
        connection.close()


def get_queue_stats(queue_name: str) -> dict[str, Any]:
    """Reads live queue depth via the RabbitMQ management HTTP API — used by
    each worker's own `/queue-status` endpoint for operational visibility."""
    settings = get_settings()
    vhost = settings.rabbitmq_vhost.strip("/") or "%2f"
    url = f"http://{settings.rabbitmq_host}:15672/api/queues/{vhost}/{queue_name}"
    try:
        response = httpx.get(url, auth=(settings.rabbitmq_user, settings.rabbitmq_password), timeout=5)
    except httpx.HTTPError as exc:
        return {"queue": queue_name, "exists": None, "error": str(exc)}

    if response.status_code == 404:
        return {"queue": queue_name, "exists": False, "messages": 0, "consumers": 0}

    response.raise_for_status()
    data = response.json()
    return {
        "queue": queue_name,
        "exists": True,
        "messages": data.get("messages", 0),
        "consumers": data.get("consumers", 0),
    }


class QueueConsumer:
    """Declares a durable queue + retry/DLQ topology and consumes forever."""

    def __init__(self, queue_name: str, routing_keys: list[str], max_retries: int = 3):
        self.queue_name = queue_name
        self.routing_keys = routing_keys
        self.max_retries = max_retries
        self.retry_queue = f"{queue_name}.retry"
        self.dlq_queue = f"{queue_name}.dlq"

    def _declare_topology(self, channel: BlockingChannel) -> None:
        _declare_exchange(channel)

        channel.queue_declare(queue=self.queue_name, durable=True)
        for rk in self.routing_keys:
            channel.queue_bind(queue=self.queue_name, exchange=EXCHANGE, routing_key=rk)

        # Retry queue: no consumer ever reads from it directly. Messages sit
        # here until their per-message TTL expires, then RabbitMQ
        # dead-letters them back onto the main queue via the default exchange.
        channel.queue_declare(
            queue=self.retry_queue,
            durable=True,
            arguments={
                "x-dead-letter-exchange": "",
                "x-dead-letter-routing-key": self.queue_name,
            },
        )

        channel.queue_declare(queue=self.dlq_queue, durable=True)

    def _on_message(self, ch: BlockingChannel, method, properties, body: bytes, handler) -> None:
        routing_key = method.routing_key
        headers = properties.headers or {}
        retry_count = int(headers.get("x-retry-count", 0))
        try:
            payload = json.loads(body.decode("utf-8"))
            handler(payload, routing_key)
            ch.basic_ack(delivery_tag=method.delivery_tag)
        except Exception as exc:  # noqa: BLE001 - route to retry/DLQ, never crash the consumer loop
            retry_count += 1
            if retry_count > self.max_retries:
                logger.error(
                    "event.failed.dead_letter",
                    queue=self.queue_name,
                    routing_key=routing_key,
                    retry_count=retry_count,
                    error=str(exc),
                )
                ch.basic_publish(
                    exchange="",
                    routing_key=self.dlq_queue,
                    body=body,
                    properties=pika.BasicProperties(
                        headers={**headers, "x-retry-count": retry_count, "x-last-error": str(exc)},
                        delivery_mode=pika.DeliveryMode.Persistent,
                    ),
                )
            else:
                delay_ms = RETRY_BASE_DELAY_MS * (2 ** (retry_count - 1))
                logger.warning(
                    "event.failed.retrying",
                    queue=self.queue_name,
                    routing_key=routing_key,
                    retry_count=retry_count,
                    delay_ms=delay_ms,
                    error=str(exc),
                )
                ch.basic_publish(
                    exchange="",
                    routing_key=self.retry_queue,
                    body=body,
                    properties=pika.BasicProperties(
                        headers={**headers, "x-retry-count": retry_count},
                        delivery_mode=pika.DeliveryMode.Persistent,
                        expiration=str(delay_ms),
                    ),
                )
            ch.basic_ack(delivery_tag=method.delivery_tag)

    def run(self, handler: Callable[[dict[str, Any], str], None]) -> None:
        """Consumes forever. Any connection-level failure — broker restart,
        network blip, forced shutdown — is treated as transient: log, back
        off, reconnect, resume. A worker's queue connection dying must never
        silently end the consumer thread (that would look identical to a
        healthy-but-idle worker from the outside)."""
        reconnect_delay_seconds = 3

        while True:
            try:
                connection = get_connection()
                channel = connection.channel()
                self._declare_topology(channel)
                channel.basic_qos(prefetch_count=1)
                channel.basic_consume(
                    queue=self.queue_name,
                    on_message_callback=lambda ch, method, properties, body: self._on_message(
                        ch, method, properties, body, handler
                    ),
                )
                logger.info("consumer.started", queue=self.queue_name, routing_keys=self.routing_keys)
                reconnect_delay_seconds = 3  # reset backoff after a successful (re)connect
                channel.start_consuming()
            except Exception as exc:  # noqa: BLE001 - any connection-level failure is transient here
                logger.warning(
                    "consumer.reconnecting",
                    queue=self.queue_name,
                    error=str(exc),
                    retry_in_seconds=reconnect_delay_seconds,
                )
                time.sleep(reconnect_delay_seconds)
                reconnect_delay_seconds = min(reconnect_delay_seconds * 2, 30)
