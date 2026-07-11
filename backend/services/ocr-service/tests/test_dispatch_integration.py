"""Integration test: seeds a document row + image in MinIO directly, drives
it through the OCR dispatch handler exactly as the queue consumer would."""
import hashlib
import io
import uuid

import pytest
from PIL import Image, ImageDraw

from shared.db import session_scope
from shared.models import Document
from shared.storage import get_storage_client

from app.services.dispatch import handle_needs_ocr_event


def _seed_image_document() -> uuid.UUID:
    img = Image.new("RGB", (600, 150), "white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 50), "PUMP P-12 ALERT", fill="black")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    data = buf.getvalue()

    document_id = uuid.uuid4()
    filename = f"ocr_test_{document_id.hex}.png"
    storage_path = f"{document_id}/{filename}"
    get_storage_client().upload_bytes(storage_path, data, content_type="image/png")

    with session_scope() as session:
        session.add(
            Document(
                document_id=document_id,
                filename=filename,
                sha256_hash=hashlib.sha256(data + document_id.bytes).hexdigest(),
                mime_type="image/png",
                file_size_bytes=len(data),
                storage_path=storage_path,
                status="needs_ocr",
                parseable=True,
            )
        )
    return document_id, storage_path


def test_ocr_dispatch_success_updates_status_and_writes_parsed_json():
    document_id, storage_path = _seed_image_document()

    handle_needs_ocr_event(
        {"document_id": str(document_id), "storage_path": storage_path, "mime_type": "image/png"},
        "document.needs_ocr",
    )

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "ocr_complete"
        assert doc.pipeline_events[-1].stage == "ocr_complete"
        assert doc.pipeline_events[-1].status == "success"

    parsed = get_storage_client().download_json(f"parsed/{document_id}.json")
    assert parsed["ocr_applied"] is True
    assert parsed["ocr_pages"][0]["confidence"] > 0


def test_ocr_dispatch_failure_marks_document_and_reraises():
    document_id = uuid.uuid4()
    filename = f"broken_{document_id.hex}.png"
    storage_path = f"{document_id}/{filename}"
    # Upload garbage bytes claiming to be a PNG — image rendering will fail.
    get_storage_client().upload_bytes(storage_path, b"not a real png", content_type="image/png")

    with session_scope() as session:
        session.add(
            Document(
                document_id=document_id,
                filename=filename,
                sha256_hash=hashlib.sha256(b"not a real png" + document_id.bytes).hexdigest(),
                mime_type="image/png",
                file_size_bytes=14,
                storage_path=storage_path,
                status="needs_ocr",
                parseable=True,
            )
        )

    with pytest.raises(Exception):
        handle_needs_ocr_event(
            {"document_id": str(document_id), "storage_path": storage_path, "mime_type": "image/png"},
            "document.needs_ocr",
        )

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "ocr_failed"
        assert doc.pipeline_events[-1].status == "failed"
