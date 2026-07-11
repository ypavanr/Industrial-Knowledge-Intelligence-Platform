import uuid

from fastapi import APIRouter, HTTPException

from shared.db import session_scope
from shared.models import Document
from shared.queue import get_queue_stats, publish_event
from shared.schemas import UploadedEvent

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
    """Manual retry: re-publishes document.uploaded for a document so it
    re-enters parsing (e.g. after fixing a bug that caused parse_failed)."""
    with session_scope() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            raise HTTPException(status_code=404, detail="document not found")
        event = UploadedEvent(
            document_id=doc.document_id,
            filename=doc.filename,
            mime_type=doc.mime_type,
            storage_path=doc.storage_path,
        )

    publish_event("document.uploaded", event)
    return {"document_id": str(document_id), "requeued": True}
