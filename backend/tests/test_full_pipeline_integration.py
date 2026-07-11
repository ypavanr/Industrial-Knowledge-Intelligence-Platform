"""End-to-end integration test for Phase 1: pushes a real file through the
live running stack via the public gateway HTTP API — exactly as the frontend
would — and asserts it reaches `metadata_extracted` with a populated
metadata row.

Precondition: `docker compose up` must already be running (all five services
+ Postgres/MinIO/RabbitMQ). This deliberately does not import any service's
internal Python packages (each service's app package is named `app`, so
cross-service imports in one process would collide) — it only talks HTTP,
which is also the most faithful way to test a system built around
independent, queue-connected services.

Run with:
    pip install -r backend/tests/requirements.txt
    pytest backend/tests/test_full_pipeline_integration.py -v
"""
import os
import time
import uuid

import httpx

GATEWAY_URL = os.environ.get("GATEWAY_URL", "http://localhost:8000")
POLL_TIMEOUT_SECONDS = 60
POLL_INTERVAL_SECONDS = 2

VALID_CLASSIFICATIONS = {
    "Inventory",
    "Inspection",
    "Vendor",
    "Manual",
    "Work Order",
    "Incident",
    "Drawing",
    "Safety",
    "Quality",
    "Maintenance",
}


def _wait_for_status(document_id: str, target_status: str, timeout: int = POLL_TIMEOUT_SECONDS) -> dict:
    deadline = time.time() + timeout
    last_status: dict = {}
    while time.time() < deadline:
        response = httpx.get(f"{GATEWAY_URL}/status/{document_id}", timeout=10)
        response.raise_for_status()
        last_status = response.json()
        if last_status["status"] == target_status:
            return last_status
        if last_status["status"].endswith("_failed"):
            raise AssertionError(f"pipeline reached a failure state before completing: {last_status}")
        time.sleep(POLL_INTERVAL_SECONDS)
    raise TimeoutError(f"document {document_id} did not reach status={target_status!r} within {timeout}s: {last_status}")


def test_csv_document_flows_through_full_pipeline_to_metadata_extracted():
    unique_marker = uuid.uuid4().hex[:8]
    csv_bytes = (
        b"work_order,equipment,part_number,vendor,failure_type,date,technician,plant\n"
        b"WO-" + unique_marker.encode() + b",Pump P-77,GASKET-991,Flowserve,Seal leak,2026-07-09,M. Chen,Southbend Terminal\n"
    )
    filename = f"full_pipeline_test_{unique_marker}.csv"

    upload_response = httpx.post(
        f"{GATEWAY_URL}/upload",
        files={"files": (filename, csv_bytes, "text/csv")},
        timeout=30,
    )
    upload_response.raise_for_status()
    results = upload_response.json()

    assert len(results) == 1
    assert results[0]["status"] == "uploaded"
    assert not results[0]["duplicate"]
    document_id = results[0]["document_id"]

    _wait_for_status(document_id, "metadata_extracted")

    detail_response = httpx.get(f"{GATEWAY_URL}/document/{document_id}", timeout=10)
    detail_response.raise_for_status()
    detail = detail_response.json()

    assert detail["status"] == "metadata_extracted"
    assert detail["classification"] in VALID_CLASSIFICATIONS
    assert 0.0 <= detail["classification_confidence"] <= 1.0

    stages_completed = {e["stage"] for e in detail["pipeline_events"] if e["status"] == "success"}
    assert {"uploaded", "parsed", "classified", "metadata_extracted"} <= stages_completed

    metadata = detail["metadata"]
    assert metadata is not None
    assert 0.0 <= metadata["extraction_confidence"] <= 1.0
    assert isinstance(metadata["safety_tags"], list)
    assert isinstance(metadata["quality_tags"], list)
    assert isinstance(metadata["extra_metadata"], dict)


def test_duplicate_upload_short_circuits_before_reprocessing():
    unique_marker = uuid.uuid4().hex[:8]
    csv_bytes = f"equipment,note\nMotor RM-{unique_marker},dedup check\n".encode()
    filename = f"dedup_test_{unique_marker}.csv"

    first = httpx.post(f"{GATEWAY_URL}/upload", files={"files": (filename, csv_bytes, "text/csv")}, timeout=30).json()
    _wait_for_status(first[0]["document_id"], "metadata_extracted")

    second = httpx.post(
        f"{GATEWAY_URL}/upload", files={"files": ("different_name.csv", csv_bytes, "text/csv")}, timeout=30
    ).json()

    assert second[0]["document_id"] == first[0]["document_id"]
    assert second[0]["duplicate"] is True
