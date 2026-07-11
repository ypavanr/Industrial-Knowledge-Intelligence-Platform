import uuid

from fastapi import APIRouter, HTTPException

from shared.db import session_scope
from shared.models import Document
from shared.queue import get_queue_stats, publish_event
from shared.schemas import NeedsOcrEvent

from app.consumer import QUEUE_NAME

router = APIRouter()


@router.get("/queue-status")
def queue_status() -> dict:
    return {
        "main": get_queue_stats(QUEUE_NAME),
        "retry": get_queue_stats(f"{QUEUE_NAME}.retry"),
        "dead_letter": get_queue_stats(f"{QUEUE_NAME}.dlq"),
    }


@router.post("/reprocess/{document_id}")
def reprocess(document_id: uuid.UUID) -> dict:
    """Manual retry: re-publishes document.needs_ocr for a document."""
    with session_scope() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            raise HTTPException(status_code=404, detail="document not found")
        event = NeedsOcrEvent(document_id=doc.document_id, storage_path=doc.storage_path, mime_type=doc.mime_type)

    publish_event("document.needs_ocr", event)
    return {"document_id": str(document_id), "requeued": True}
