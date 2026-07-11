"""Classification pipeline: read normalized text -> classify via LLM (with
its own bounded retry) -> store result -> publish document.classified.

The LLM call retry (max 3 attempts, exponential backoff) is intentionally
handled here rather than by the queue consumer's retry/DLQ mechanism: after
those 3 attempts are exhausted, the document is marked classification_failed
as a terminal, auditable state rather than being requeued for the consumer
to retry again from scratch.
"""
import uuid

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent
from shared.queue import publish_event
from shared.schemas import ClassifiedEvent
from shared.storage import get_storage_client
from shared.utils import retry_with_backoff

from app.services.classify import ClassificationResult, classify_text

logger = get_logger(__name__)

MAX_LLM_ATTEMPTS = 3


def handle_parsed_or_ocr_event(payload: dict, routing_key: str) -> None:
    document_id = uuid.UUID(payload["document_id"])
    parsed_json_path = payload["parsed_json_path"]

    parsed = get_storage_client().download_json(parsed_json_path)
    text = parsed.get("text", "")

    try:
        classify_with_retry = retry_with_backoff(
            max_attempts=MAX_LLM_ATTEMPTS, base_delay_seconds=2.0, exceptions=(Exception,)
        )(classify_text)
        result: ClassificationResult = classify_with_retry(text)
    except Exception as exc:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc is not None:
                doc.status = "classification_failed"
            session.add(
                PipelineEvent(
                    document_id=document_id,
                    stage="classified",
                    status="failed",
                    error_message=f"LLM classification failed after {MAX_LLM_ATTEMPTS} attempts: {exc}",
                )
            )
        logger.error("classifier.failed", document_id=str(document_id), error=str(exc))
        return  # terminal state — do not re-raise into the queue-level retry/DLQ

    with session_scope() as session:
        doc = session.get(Document, document_id)
        doc.status = "classified"
        doc.classification = result.label
        doc.classification_confidence = result.confidence
        session.add(PipelineEvent(document_id=document_id, stage="classified", status="success"))

    publish_event(
        "document.classified",
        ClassifiedEvent(document_id=document_id, classification=result.label, confidence=result.confidence),
    )
    logger.info("classifier.classified", document_id=str(document_id), classification=result.label, confidence=result.confidence)
