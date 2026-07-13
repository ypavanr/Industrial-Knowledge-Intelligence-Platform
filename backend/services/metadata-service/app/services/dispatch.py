import uuid

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent

logger = get_logger(__name__)

def handle_routed_event(payload: dict, routing_key: str) -> None:
    document_id = uuid.UUID(payload["document_id"])
    logger.info("Received document.routed event in metadata-service (stubbed).", document_id=str(document_id))

    with session_scope() as session:
        doc = session.get(Document, document_id)
        if doc:
            doc.status = "pending_extraction"
            
        session.add(
            PipelineEvent(
                document_id=document_id,
                stage="metadata_stub",
                status="success",
                error_message="Metadata is stubbed. Awaiting future implementation."
            )
        )
