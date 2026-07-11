import uuid

from fastapi import APIRouter, HTTPException

from shared.db import session_scope
from shared.models import Document
from shared.queue import get_queue_stats, publish_event
from shared.schemas import ParsedEvent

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
    """Manual retry: re-publishes document.parsed (both document.parsed and
    document.ocr_complete are handled identically since they carry the same
    parsed_json_path shape)."""
    with session_scope() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            raise HTTPException(status_code=404, detail="document not found")

    publish_event("document.parsed", ParsedEvent(document_id=document_id, parsed_json_path=f"parsed/{document_id}.json"))
    return {"document_id": str(document_id), "requeued": True}
