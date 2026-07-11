"""Integration test: ingests a document row + MinIO object directly (bypassing
the ingestion-service HTTP API), then drives it through the parser dispatch
handler exactly as the queue consumer would, against live Postgres/MinIO.
"""
import uuid

from shared.db import session_scope
from shared.models import Document
from shared.storage import get_storage_client

from app.services.dispatch import handle_uploaded_event

CSV_BYTES = b"equipment,failure\nRM-05,bearing wear\n"


def _seed_document(mime_type: str, data: bytes, filename: str, parseable: bool = True) -> uuid.UUID:
    import hashlib

    document_id = uuid.uuid4()
    storage_path = f"{document_id}/{filename}"
    get_storage_client().upload_bytes(storage_path, data, content_type=mime_type)

    with session_scope() as session:
        session.add(
            Document(
                document_id=document_id,
                filename=filename,
                sha256_hash=hashlib.sha256(data + str(document_id).encode()).hexdigest(),
                mime_type=mime_type,
                file_size_bytes=len(data),
                storage_path=storage_path,
                status="uploaded",
                parseable=parseable,
            )
        )
    return document_id


def test_csv_document_ends_in_parsed_status_with_json_in_minio():
    filename = f"wo_{uuid.uuid4().hex}.csv"
    document_id = _seed_document("text/csv", CSV_BYTES, filename)

    handle_uploaded_event(
        {"document_id": str(document_id), "filename": filename, "mime_type": "text/csv", "storage_path": f"{document_id}/{filename}"},
        "document.uploaded",
    )

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "parsed"
        assert doc.pipeline_events[-1].stage == "parsed"
        assert doc.pipeline_events[-1].status == "success"

    parsed = get_storage_client().download_json(f"parsed/{document_id}.json")
    assert parsed["requires_ocr"] is False
    assert "RM-05" in parsed["text"]


def test_unparseable_format_is_skipped_not_parsed():
    filename = f"drawing_{uuid.uuid4().hex}.dwg"
    document_id = _seed_document("application/acad", b"not a real dwg", filename, parseable=False)

    handle_uploaded_event(
        {"document_id": str(document_id), "filename": filename, "mime_type": "application/acad", "storage_path": f"{document_id}/{filename}"},
        "document.uploaded",
    )

    with session_scope() as session:
        doc = session.get(Document, document_id)
        # status untouched (still "uploaded") — skip doesn't rewrite it, only logs the skip.
        assert doc.status == "uploaded"
        assert doc.pipeline_events[-1].stage == "parsed"
        assert doc.pipeline_events[-1].status == "skipped"
