"""Integration test: seeds a parsed-JSON artifact + document row directly,
drives it through the classifier dispatch handler with a fake LLM provider
injected in place of `classify_text`, against live Postgres/MinIO/RabbitMQ.
"""
import hashlib
import uuid

from shared.db import session_scope
from shared.models import Document
from shared.storage import get_storage_client

from app.services.classify import ClassificationResult
from app.services.dispatch import handle_parsed_or_ocr_event


def _seed_parsed_document(text: str) -> uuid.UUID:
    document_id = uuid.uuid4()
    filename = f"classify_test_{document_id.hex}.txt"
    storage_path = f"{document_id}/{filename}"

    storage_client = get_storage_client()
    storage_client.upload_bytes(storage_path, text.encode(), content_type="text/plain")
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
                status="parsed",
                parseable=True,
            )
        )
    return document_id


def test_successful_classification_updates_document_and_publishes_event(monkeypatch):
    document_id = _seed_parsed_document("Work order WO-1042 for compressor bearing replacement.")

    monkeypatch.setattr(
        "app.services.dispatch.classify_text",
        lambda text: ClassificationResult(label="Work Order", confidence=0.95),
    )

    handle_parsed_or_ocr_event(
        {"document_id": str(document_id), "parsed_json_path": f"parsed/{document_id}.json"},
        "document.parsed",
    )

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "classified"
        assert doc.classification == "Work Order"
        assert doc.classification_confidence == 0.95
        assert doc.pipeline_events[-1].stage == "classified"
        assert doc.pipeline_events[-1].status == "success"


def test_llm_failure_marks_classification_failed_without_raising(monkeypatch):
    document_id = _seed_parsed_document("Some ambiguous document text.")

    def _always_fails(text):
        raise RuntimeError("simulated LLM outage")

    monkeypatch.setattr("app.services.dispatch.classify_text", _always_fails)

    # Should NOT raise — failure is terminal and handled inline, not pushed
    # back to the queue-level retry/DLQ mechanism.
    handle_parsed_or_ocr_event(
        {"document_id": str(document_id), "parsed_json_path": f"parsed/{document_id}.json"},
        "document.parsed",
    )

    with session_scope() as session:
        doc = session.get(Document, document_id)
        assert doc.status == "classification_failed"
        assert doc.classification is None
        assert doc.pipeline_events[-1].stage == "classified"
        assert doc.pipeline_events[-1].status == "failed"
        assert "simulated LLM outage" in doc.pipeline_events[-1].error_message
