from shared.queue import QueueConsumer

from app.services.dispatch import handle_uploaded_event

QUEUE_NAME = "document-router-service"
ROUTING_KEYS = ["document.uploaded"]


def start_consuming() -> None:
    QueueConsumer(queue_name=QUEUE_NAME, routing_keys=ROUTING_KEYS, max_retries=3).run(handle_uploaded_event)
