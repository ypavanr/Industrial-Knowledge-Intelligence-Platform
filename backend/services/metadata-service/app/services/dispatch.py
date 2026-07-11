"""Metadata extraction pipeline: read normalized text -> extract structured
fields via LLM (bounded retry, same policy as the classifier) -> upsert the
metadata row (typed columns + JSONB catch-all) -> publish
document.metadata_extracted. This is the end of Phase 1 — chunking/embedding
workers subscribe to this same event later without touching this service.
"""
import uuid

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, Metadata, PipelineEvent
from shared.queue import publish_event
from shared.schemas import MetadataExtractedEvent
from shared.storage import get_storage_client
from shared.utils import retry_with_backoff

from app.services.extract import ExtractedMetadata, extract_metadata

logger = get_logger(__name__)

MAX_LLM_ATTEMPTS = 3


def _parsed_json_path(document_id: uuid.UUID) -> str:
    return f"parsed/{document_id}.json"


def handle_classified_event(payload: dict, routing_key: str) -> None:
    document_id = uuid.UUID(payload["document_id"])

    parsed = get_storage_client().download_json(_parsed_json_path(document_id))
    text = parsed.get("text", "")

    try:
        extract_with_retry = retry_with_backoff(
            max_attempts=MAX_LLM_ATTEMPTS, base_delay_seconds=2.0, exceptions=(Exception,)
        )(extract_metadata)
        result: ExtractedMetadata = extract_with_retry(text)
    except Exception as exc:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc is not None:
                doc.status = "metadata_extraction_failed"
            session.add(
                PipelineEvent(
                    document_id=document_id,
                    stage="metadata_extracted",
                    status="failed",
                    error_message=f"LLM metadata extraction failed after {MAX_LLM_ATTEMPTS} attempts: {exc}",
                )
            )
        logger.error("metadata.failed", document_id=str(document_id), error=str(exc))
        return  # terminal state — do not re-raise into the queue-level retry/DLQ

    with session_scope() as session:
        # Metadata.document_id isn't the primary key (id is), so look it up explicitly.
        existing = session.query(Metadata).filter_by(document_id=document_id).one_or_none()

        if existing is None:
            existing = Metadata(document_id=document_id)
            session.add(existing)

        existing.equipment = result.equipment
        existing.asset_id = result.asset_id
        existing.machine = result.machine
        existing.part_number = result.part_number
        existing.vendor = result.vendor
        existing.department = result.department
        existing.failure_type = result.failure_type
        existing.work_order = result.work_order
        existing.serial_number = result.serial_number
        existing.drawing_number = result.drawing_number
        existing.doc_date = result.doc_date
        existing.revision = result.revision
        existing.technician = result.technician
        existing.plant = result.plant
        existing.location = result.location
        existing.safety_tags = result.safety_tags
        existing.quality_tags = result.quality_tags
        existing.extraction_confidence = result.extraction_confidence
        existing.extra_metadata = result.extra_metadata

        doc = session.get(Document, document_id)
        doc.status = "metadata_extracted"
        session.add(PipelineEvent(document_id=document_id, stage="metadata_extracted", status="success"))

    publish_event("document.metadata_extracted", MetadataExtractedEvent(document_id=document_id))
    logger.info(
        "metadata.extracted",
        document_id=str(document_id),
        equipment=result.equipment,
        confidence=result.extraction_confidence,
    )
