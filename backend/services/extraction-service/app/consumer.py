import json
from shared.queue.rabbitmq import QueueConsumer
from shared.logging import get_logger
from app.services.dispatch import handle_routed_event

logger = get_logger(__name__)

QUEUE_NAME = "extraction-service"
ROUTING_KEYS = ["document.routed"]

def start_consuming():
    consumer = QueueConsumer(queue_name=QUEUE_NAME, routing_keys=ROUTING_KEYS)
    
    def callback(payload, routing_key):
        handle_routed_event(payload, routing_key)
        
    consumer.run(callback)
