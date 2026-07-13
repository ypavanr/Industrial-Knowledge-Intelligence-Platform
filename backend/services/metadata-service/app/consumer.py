from shared.queue import QueueConsumer

from app.services.dispatch import handle_routed_event

QUEUE_NAME = "metadata-service"
ROUTING_KEYS = ["document.routed"]


def start_consuming() -> None:
    QueueConsumer(queue_name=QUEUE_NAME, routing_keys=ROUTING_KEYS, max_retries=3).run(handle_routed_event)
