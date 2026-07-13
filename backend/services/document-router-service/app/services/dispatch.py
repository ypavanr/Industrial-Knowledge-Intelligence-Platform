import uuid
import os

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent, DocumentRouting
from shared.queue import publish_event
from shared.schemas.routing import DocumentRoutedEvent
from shared.storage import get_storage_client

from app.router import DocumentRouterEngine

logger = get_logger(__name__)

# Initialize engine globally
config_path = os.environ.get("ROUTER_CONFIG_PATH", "/app/app/config.yaml")
router_engine = DocumentRouterEngine(config_path)

def handle_uploaded_event(payload: dict, routing_key: str) -> None:
    document_id = uuid.UUID(payload["document_id"])
    
    with session_scope() as session:
        doc = session.get(Document, document_id)
        if not doc:
            logger.error("Document not found", document_id=str(document_id))
            return
        filename = doc.filename
        storage_path = doc.storage_path

    # Download file to temp path
    storage_client = get_storage_client()
    local_path = f"/tmp/{document_id}_{filename}"
    try:
        storage_client.download_file(storage_path, local_path)
    except Exception as e:
        logger.error("Failed to download file from storage", document_id=str(document_id), error=str(e))
        return

    try:
        # Route document
        routing_result = router_engine.route_document(document_id, local_path, filename)

        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc:
                doc.status = "routed"
                doc.classification = routing_result.document_type
                doc.classification_confidence = routing_result.confidence
                
            # Create DocumentRouting row
            doc_routing = DocumentRouting(
                document_id=document_id,
                document_type=routing_result.document_type,
                confidence=routing_result.confidence,
                classification_method=routing_result.classification_method,
                requires_llm_classification=routing_result.requires_llm_classification,
                recommended_pipeline=routing_result.recommended_pipeline,
                routing_result=routing_result.model_dump(mode="json"),
            )
            session.add(doc_routing)
            
            session.add(PipelineEvent(
                document_id=document_id,
                stage="routed",
                status="success"
            ))

        # Publish document.routed event
        routed_event = DocumentRoutedEvent(
            document_id=document_id,
            routing_result=routing_result
        )
        publish_event("document.routed", routed_event)
        logger.info("document.routed published", document_id=str(document_id))

    except Exception as exc:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc:
                doc.status = "routing_failed"
            session.add(
                PipelineEvent(
                    document_id=document_id,
                    stage="routed",
                    status="failed",
                    error_message=f"Routing failed: {exc}",
                )
            )
        logger.error("router.failed", document_id=str(document_id), error=str(exc))
    finally:
        # Clean up local file
        if os.path.exists(local_path):
            os.remove(local_path)
