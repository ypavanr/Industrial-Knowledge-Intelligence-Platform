import uuid
import os
from typing import Any

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent, ExtractionResult
from shared.schemas.routing import DocumentRoutedEvent
from shared.schemas.extraction import ExtractionResultSchema, DocumentExtractedEvent
from shared.queue.rabbitmq import publish_event
from shared.storage.minio_client import get_storage_client

# We will lazily load ExtractorEngine to prevent huge memory spikes on startup if not needed immediately
from app.services.extractor import ExtractorEngine

logger = get_logger(__name__)

extractor_engine = None

def get_extractor():
    global extractor_engine
    if extractor_engine is None:
        logger.info("Initializing ExtractorEngine (loading models)...")
        extractor_engine = ExtractorEngine()
    return extractor_engine

def handle_routed_event(payload: dict[str, Any], routing_key: str) -> None:
    event = DocumentRoutedEvent(**payload)
    document_id = event.document_id
    routing_result = event.routing_result
    
    logger.info("Extraction started", document_id=str(document_id), document_type=routing_result.document_type)

    with session_scope() as session:
        doc = session.get(Document, document_id)
        if doc:
            doc.status = "extracting"
            
        session.add(
            PipelineEvent(
                document_id=document_id,
                stage="extraction_started",
                status="in_progress"
            )
        )
        
    storage_client = get_storage_client()
    local_path = f"/tmp/{document_id}_ext_{routing_result.file.extension}"
    
    try:
        # Download file
        with session_scope() as session:
            doc = session.get(Document, document_id)
            storage_path = doc.storage_path
            
        storage_client.download_file(storage_path, local_path)
        
        # Run extraction
        extractor = get_extractor()
        extraction_data = extractor.extract(local_path, routing_result)
        
        # Save results
        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc:
                doc.status = "extracted"
                
            db_ext = ExtractionResult(
                document_id=document_id,
                document_type=routing_result.document_type,
                extracted_text=extraction_data.text,
                tables=[t.model_dump() for t in extraction_data.tables],
                entities=[e.model_dump() for e in extraction_data.entities],
                ocr_engine_log=[o.model_dump() for o in extraction_data.ocr_escalations],
                validation_flags=extraction_data.validation_flags.model_dump(),
                low_confidence=len(extraction_data.validation_flags.low_confidence_pages) > 0
            )
            session.merge(db_ext)  # Use merge in case it already exists somehow
            
            session.add(
                PipelineEvent(
                    document_id=document_id,
                    stage="extraction_completed",
                    status="success"
                )
            )

        # Publish event
        out_event = DocumentExtractedEvent(
            document_id=document_id,
            extraction_result=ExtractionResultSchema(
                document_id=document_id,
                document_type=routing_result.document_type,
                extraction=extraction_data
            )
        )
        publish_event("document.extracted", out_event)
        logger.info("Extraction successful", document_id=str(document_id))
        
    except Exception as exc:
        logger.exception("Extraction failed", document_id=str(document_id), error=str(exc))
        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc:
                doc.status = "extraction_failed"
            session.add(
                PipelineEvent(
                    document_id=document_id,
                    stage="extraction_failed",
                    status="failed",
                    error_message=str(exc)
                )
            )
    finally:
        if os.path.exists(local_path):
            os.remove(local_path)
