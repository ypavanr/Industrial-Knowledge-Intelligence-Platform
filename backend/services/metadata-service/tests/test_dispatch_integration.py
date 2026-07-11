"""Integration test: seeds a classified document + parsed-JSON artifact
directly, drives it through the metadata dispatch handler with a fake LLM
result injected in place of the real extraction call.
"""
import hashlib
import uuid

from shared.db import session_scope
from shared.models import Document, Metadata
from shared.storage import get_storage_client

from app.services.dispatch import handle_classified_event
from app.services.extract import ExtractedMetadata


def _seed_classified_document(text: str) -> uuid.UUID:
    document_id = uuid.uuid4()
    filename = f"metadata_test_{document_id.hex}.txt"
    storage_path = f"{document_id}/{filename}"

    storage_client = get_storage_client()
    storage_client.upload_json(
        f"parsed/{document_id}.json",
        {
            "document_id": str(document_id),
            "filename": filename,
            "text": text,
            "tables": [],
            "images": [],
            "pages": 1,
            "requires_ocr": False,
            "page_texts": [],
            "hierarchy": [],
            "parser": "test-fixture",
            "ocr_applied": False,
            "ocr_pages": [],
        },
    )

    with session_scope() as session:
        session.add(
            Document(
                document_id=document_id,
                filename=filename,
                sha256_hash=hashlib.sha256(text.encode() + document_id.bytes).hexdigest(),
                mime_type="text/plain",
                file_size_bytes=len(text),
                storage_path=storage_path,
                status="classified",
                classification="Work Order",
                classification_confidence=0.9,
                parseable=True,
            )
        )
    return document_id


def test_successful_extraction_upserts_metadata_and_publishes_event(monkeypatch):
    document_id = _seed_classified_document("Work order WO-1042 for compressor bearing replacement.")

    fake_result = ExtractedMetadata(
        equipment="Compressor C-204",
        work_order="WO-1042",
        extraction_confidence=0.9,
        extra_metadata={"rca_number": "RCA-1042"},
    )
    monkeypatch.setattr("app.services.dispatch.extract_metadata", lambda text: fake_result)

    handle_classified_event({"document_id": str(document_id)}, "document.classified")

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "metadata_extracted"
        assert doc.pipeline_events[-1].stage == "metadata_extracted"
        assert doc.pipeline_events[-1].status == "success"

        metadata = session.query(Metadata).filter_by(document_id=document_id).one()
        assert metadata.equipment == "Compressor C-204"
        assert metadata.work_order == "WO-1042"
        assert metadata.extra_metadata == {"rca_number": "RCA-1042"}


def test_reprocessing_upserts_rather_than_duplicates(monkeypatch):
    document_id = _seed_classified_document("Second pass text.")

    monkeypatch.setattr(
        "app.services.dispatch.extract_metadata",
        lambda text: ExtractedMetadata(equipment="First Pass", extraction_confidence=0.5),
    )
    handle_classified_event({"document_id": str(document_id)}, "document.classified")

    monkeypatch.setattr(
        "app.services.dispatch.extract_metadata",
        lambda text: ExtractedMetadata(equipment="Second Pass", extraction_confidence=0.8),
    )
    handle_classified_event({"document_id": str(document_id)}, "document.classified")

    with session_scope() as session:
        rows = session.query(Metadata).filter_by(document_id=document_id).all()
        assert len(rows) == 1
        assert rows[0].equipment == "Second Pass"


def test_llm_failure_marks_metadata_extraction_failed_without_raising(monkeypatch):
    document_id = _seed_classified_document("Ambiguous text.")

    def _always_fails(text):
        raise RuntimeError("simulated LLM outage")

    monkeypatch.setattr("app.services.dispatch.extract_metadata", _always_fails)

    handle_classified_event({"document_id": str(document_id)}, "document.classified")

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "metadata_extraction_failed"
        assert doc.pipeline_events[-1].stage == "metadata_extracted"
        assert doc.pipeline_events[-1].status == "failed"
