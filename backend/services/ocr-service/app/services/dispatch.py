"""OCR pipeline: render pages -> OCR each page in parallel -> merge into the
document's existing normalized parsed-JSON artifact -> publish document.ocr_complete.
"""
import uuid
from concurrent.futures import ThreadPoolExecutor

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent
from shared.queue import publish_event
from shared.schemas import OcrCompleteEvent, OcrPageResult, ParsedDocument, ParsedPageText
from shared.storage import get_storage_client

from app.services.ocr_engine import get_ocr_engine
from app.services.render_pages import render_pages

logger = get_logger(__name__)

MAX_PARALLEL_PAGES = 4


def _parsed_json_path(document_id: uuid.UUID) -> str:
    return f"parsed/{document_id}.json"


def _ocr_all_pages(images) -> list[OcrPageResult]:
    engine = get_ocr_engine()

    def _ocr_one(index_image):
        index, image = index_image
        text, confidence = engine.ocr_image(image)
        return OcrPageResult(page=index + 1, text=text, confidence=confidence)

    with ThreadPoolExecutor(max_workers=min(MAX_PARALLEL_PAGES, max(len(images), 1))) as executor:
        results = list(executor.map(_ocr_one, enumerate(images)))

    return sorted(results, key=lambda r: r.page)


def handle_needs_ocr_event(payload: dict, routing_key: str) -> None:
    document_id = uuid.UUID(payload["document_id"])
    storage_path = payload["storage_path"]
    mime_type = payload["mime_type"]

    storage_client = get_storage_client()

    try:
        data = storage_client.download_bytes(storage_path)
        images = render_pages(mime_type, data)
        page_results = _ocr_all_pages(images)
    except Exception as exc:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            if doc is not None:
                doc.status = "ocr_failed"
            session.add(
                PipelineEvent(document_id=document_id, stage="ocr_complete", status="failed", error_message=str(exc))
            )
        logger.error("ocr.failed", document_id=str(document_id), error=str(exc))
        raise

    parsed_json_path = _parsed_json_path(document_id)
    parsed_doc = _load_or_init_parsed_document(storage_client, document_id, parsed_json_path)

    full_text = "\n\n".join(r.text for r in page_results if r.text)
    parsed_doc.text = full_text
    parsed_doc.page_texts = [ParsedPageText(page=r.page, text=r.text) for r in page_results]
    parsed_doc.pages = len(images)
    parsed_doc.ocr_applied = True
    parsed_doc.ocr_pages = page_results

    storage_client.upload_json(parsed_json_path, parsed_doc.model_dump(mode="json"))

    with session_scope() as session:
        doc = session.get(Document, document_id)
        doc.status = "ocr_complete"
        session.add(PipelineEvent(document_id=document_id, stage="ocr_complete", status="success"))

    publish_event("document.ocr_complete", OcrCompleteEvent(document_id=document_id, parsed_json_path=parsed_json_path))

    avg_conf = sum(r.confidence for r in page_results) / len(page_results) if page_results else 0.0
    logger.info("ocr.complete", document_id=str(document_id), pages=len(images), avg_confidence=round(avg_conf, 3))


def _load_or_init_parsed_document(storage_client, document_id: uuid.UUID, parsed_json_path: str) -> ParsedDocument:
    """The parser worker always writes a stub parsed-JSON before routing to
    OCR, but we fall back to a fresh document if it's ever missing."""
    if storage_client.exists(parsed_json_path):
        return ParsedDocument.model_validate(storage_client.download_json(parsed_json_path))

    with session_scope() as session:
        doc = session.get(Document, document_id)
        filename = doc.filename if doc is not None else str(document_id)

    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text="",
        pages=1,
        requires_ocr=True,
        parser="ocr-fallback",
    )
