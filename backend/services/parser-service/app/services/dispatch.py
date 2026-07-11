"""Routes a document to the right parser by MIME type, normalizes the
result, writes it to MinIO, updates Postgres, and publishes the next event.
"""
import uuid

from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent
from shared.queue import publish_event
from shared.schemas import NeedsOcrEvent, ParsedDocument, ParsedEvent, ParsedImage
from shared.storage import get_storage_client

from app.services.parsers.csv_parser import parse_csv
from app.services.parsers.docx_parser import parse_docx
from app.services.parsers.dxf_parser import parse_dxf
from app.services.parsers.eml_parser import parse_eml
from app.services.parsers.html_parser import parse_html
from app.services.parsers.pdf_parser import parse_pdf
from app.services.parsers.xlsx_parser import parse_xlsx

logger = get_logger(__name__)

IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/tiff"}

PARSED_JSON_PREFIX = "parsed"


def _parsed_json_path(document_id: uuid.UUID) -> str:
    return f"{PARSED_JSON_PREFIX}/{document_id}.json"


def _image_stub(document_id: uuid.UUID, filename: str) -> ParsedDocument:
    """Images are routed straight to OCR — no text extraction is attempted here."""
    return ParsedDocument(
        document_id=document_id,
        filename=filename,
        text="",
        tables=[],
        images=[ParsedImage(index=0)],
        pages=1,
        requires_ocr=True,
        parser="none-image-passthrough",
    )


def _parse(document_id: uuid.UUID, filename: str, mime_type: str, data: bytes) -> ParsedDocument:
    if mime_type in IMAGE_MIME_TYPES:
        return _image_stub(document_id, filename)
    if mime_type == "application/pdf":
        return parse_pdf(document_id, filename, data)
    if mime_type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        return parse_docx(document_id, filename, data)
    if mime_type == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":
        return parse_xlsx(document_id, filename, data)
    if mime_type == "text/csv":
        return parse_csv(document_id, filename, data)
    if mime_type == "text/html":
        return parse_html(document_id, filename, data)
    if mime_type == "message/rfc822":
        return parse_eml(document_id, filename, data)
    if mime_type == "image/vnd.dxf":
        return parse_dxf(document_id, filename, data)

    raise ValueError(f"no parser registered for mime_type={mime_type}")


def handle_uploaded_event(payload: dict, routing_key: str) -> None:
    document_id = uuid.UUID(payload["document_id"])
    filename = payload["filename"]
    mime_type = payload["mime_type"]
    storage_path = payload["storage_path"]

    with session_scope() as session:
        doc = session.get(Document, document_id)
        if doc is None:
            logger.warning("parser.document_missing", document_id=str(document_id))
            return
        parseable = doc.parseable

    if not parseable:
        with session_scope() as session:
            session.add(
                PipelineEvent(
                    document_id=document_id,
                    stage="parsed",
                    status="skipped",
                    error_message="format not structurally parseable (passthrough storage only)",
                )
            )
        logger.info("parser.skipped_unparseable", document_id=str(document_id), mime_type=mime_type)
        return

    storage_client = get_storage_client()

    try:
        data = storage_client.download_bytes(storage_path)
        parsed = _parse(document_id, filename, mime_type, data)
    except Exception as exc:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            doc.status = "parse_failed"
            session.add(
                PipelineEvent(document_id=document_id, stage="parsed", status="failed", error_message=str(exc))
            )
        logger.error("parser.failed", document_id=str(document_id), error=str(exc))
        raise

    parsed_json_path = _parsed_json_path(document_id)
    storage_client.upload_json(parsed_json_path, parsed.model_dump(mode="json"))

    if parsed.requires_ocr:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            doc.status = "needs_ocr"
            session.add(PipelineEvent(document_id=document_id, stage="needs_ocr", status="success"))
        publish_event(
            "document.needs_ocr",
            NeedsOcrEvent(document_id=document_id, storage_path=storage_path, mime_type=mime_type),
        )
        logger.info("parser.needs_ocr", document_id=str(document_id))
    else:
        with session_scope() as session:
            doc = session.get(Document, document_id)
            doc.status = "parsed"
            session.add(PipelineEvent(document_id=document_id, stage="parsed", status="success"))
        publish_event(
            "document.parsed",
            ParsedEvent(document_id=document_id, parsed_json_path=parsed_json_path),
        )
        logger.info("parser.parsed", document_id=str(document_id), pages=parsed.pages)
