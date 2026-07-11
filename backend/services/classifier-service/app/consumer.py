from shared.queue import QueueConsumer

from app.services.dispatch import handle_parsed_or_ocr_event

QUEUE_NAME = "classifier-service"
ROUTING_KEYS = ["document.parsed", "document.ocr_complete"]


def start_consuming() -> None:
    QueueConsumer(queue_name=QUEUE_NAME, routing_keys=ROUTING_KEYS, max_retries=3).run(handle_parsed_or_ocr_event)
