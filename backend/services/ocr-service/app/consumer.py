from shared.queue import QueueConsumer

from app.services.dispatch import handle_needs_ocr_event

QUEUE_NAME = "ocr-service"
ROUTING_KEYS = ["document.needs_ocr"]


def start_consuming() -> None:
    QueueConsumer(queue_name=QUEUE_NAME, routing_keys=ROUTING_KEYS, max_retries=3).run(handle_needs_ocr_event)
