"""Integration test: pushes a real file through ingestion end-to-end against
live Postgres/MinIO/RabbitMQ (requires `docker compose up` to be running).
"""
import uuid

import pytest

from shared.db import session_scope
from shared.models import Document
from shared.storage import get_storage_client

from app.services.ingest import process_upload_batch

def _unique_pdf_bytes() -> bytes:
    """Content (not just filename) must be unique per test run — dedup is
    based on the SHA-256 of file bytes, and the DB persists across separate
    `docker compose run` invocations of this suite."""
    marker = uuid.uuid4().hex.encode()
    return (
        b"%PDF-1.4\n1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj\n"
        b"2 0 obj<< /Type /Pages /Kids [] /Count 0 >>endobj\ntrailer<< /Root 1 0 R >>\n%%EOF\n%"
        + marker
    )


@pytest.fixture(autouse=True)
def _cleanup():
    yield


def test_ingest_single_pdf_creates_document_row_and_storage_object():
    unique_name = f"integration_test_{uuid.uuid4().hex}.pdf"
    pdf_bytes = _unique_pdf_bytes()
    results = process_upload_batch([(unique_name, pdf_bytes)])

    assert len(results) == 1
    item = results[0]
    assert item.status == "uploaded"
    assert item.document_id is not None
    assert not item.duplicate

    with session_scope() as session:
        doc = session.get(Document, item.document_id)
        assert doc is not None
        assert doc.filename == unique_name
        assert doc.mime_type == "application/pdf"
        assert doc.parseable is True
        assert doc.status == "uploaded"
        assert len(doc.pipeline_events) == 1
        assert doc.pipeline_events[0].stage == "uploaded"

        storage = get_storage_client()
        stored = storage.download_bytes(doc.storage_path)
        assert stored == pdf_bytes


def test_duplicate_upload_returns_existing_document_id():
    unique_name = f"integration_test_dup_{uuid.uuid4().hex}.pdf"
    pdf_bytes = _unique_pdf_bytes()
    first = process_upload_batch([(unique_name, pdf_bytes)])
    second = process_upload_batch([(unique_name + "_again", pdf_bytes)])

    assert first[0].document_id == second[0].document_id
    assert second[0].duplicate is True


def test_zip_archive_extracts_and_ingests_members():
    import io
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(f"nested_{uuid.uuid4().hex}.pdf", _unique_pdf_bytes())
        zf.writestr(f"nested_{uuid.uuid4().hex}.pdf", _unique_pdf_bytes())

    results = process_upload_batch([("archive.zip", buf.getvalue())])
    assert len(results) == 2
    assert all(r.status == "uploaded" for r in results)


def test_denylisted_executable_is_rejected():
    results = process_upload_batch([("payload.exe", b"MZ" + b"\x00" * 100)])
    assert results[0].status == "failed"
    assert results[0].document_id is None
