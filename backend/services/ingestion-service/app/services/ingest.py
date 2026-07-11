"""Core ingestion logic: sniff -> (maybe extract zip) -> dedup -> store -> record -> publish.

One bad file in a batch (corrupt zip member, oversized file, denylisted
type) must not fail the rest of the batch, so every entry point here returns
an UploadResponseItem instead of raising.
"""
import io
import uuid
import zipfile
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from shared.config import get_settings
from shared.db import session_scope
from shared.logging import get_logger
from shared.models import Document, PipelineEvent
from shared.queue import publish_event
from shared.schemas import UploadedEvent, UploadResponseItem
from shared.storage import get_storage_client
from shared.utils import sha256_bytes

from app.services.file_types import is_denylisted, is_parseable, is_zip, sanitize_relative_path, sniff_mime_type

logger = get_logger(__name__)

# Anti zip-bomb guards (in addition to the configurable recursion depth).
MAX_ZIP_MEMBERS = 5000
MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES = 2 * 1024 * 1024 * 1024  # 2GB


@dataclass
class _ZipBudget:
    members_seen: int = 0
    total_uncompressed: int = 0


def process_upload_batch(files: list[tuple[str, bytes]]) -> list[UploadResponseItem]:
    results: list[UploadResponseItem] = []
    for filename, data in files:
        try:
            results.extend(_process_entry(filename, data, depth=0, budget=_ZipBudget()))
        except Exception as exc:  # noqa: BLE001 - never let one bad file kill the batch
            logger.error("ingest.entry_failed", filename=filename, error=str(exc))
            results.append(
                UploadResponseItem(document_id=None, filename=filename, status="failed", error=str(exc))
            )
    return results


def _process_entry(filename: str, data: bytes, depth: int, budget: _ZipBudget) -> list[UploadResponseItem]:
    settings = get_settings()

    if not data:
        return [UploadResponseItem(document_id=None, filename=filename, status="failed", error="empty file")]

    mime_type = sniff_mime_type(data, filename)

    if is_zip(mime_type, filename):
        if depth >= settings.max_zip_recursion_depth:
            return [
                UploadResponseItem(
                    document_id=None,
                    filename=filename,
                    status="failed",
                    error=f"zip recursion depth exceeded (max {settings.max_zip_recursion_depth})",
                )
            ]
        return _extract_and_process_zip(filename, data, depth, budget)

    return [_ingest_single_file(filename, data, mime_type)]


def _extract_and_process_zip(filename: str, data: bytes, depth: int, budget: _ZipBudget) -> list[UploadResponseItem]:
    results: list[UploadResponseItem] = []
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue

                budget.members_seen += 1
                budget.total_uncompressed += info.file_size
                if budget.members_seen > MAX_ZIP_MEMBERS or budget.total_uncompressed > MAX_ZIP_TOTAL_UNCOMPRESSED_BYTES:
                    results.append(
                        UploadResponseItem(
                            document_id=None,
                            filename=info.filename,
                            status="failed",
                            error="zip archive exceeds member count / total size safety limits",
                        )
                    )
                    break

                try:
                    member_bytes = zf.read(info)
                except Exception as exc:  # noqa: BLE001 - corrupt member, skip it
                    results.append(
                        UploadResponseItem(document_id=None, filename=info.filename, status="failed", error=str(exc))
                    )
                    continue

                results.extend(_process_entry(info.filename, member_bytes, depth + 1, budget))
    except zipfile.BadZipFile as exc:
        results.append(UploadResponseItem(document_id=None, filename=filename, status="failed", error=f"corrupt zip archive: {exc}"))

    return results


def _ingest_single_file(filename: str, data: bytes, mime_type: str) -> UploadResponseItem:
    settings = get_settings()
    size = len(data)

    if size > settings.max_upload_size_bytes:
        return UploadResponseItem(
            document_id=None,
            filename=filename,
            status="failed",
            error=f"file too large ({size} bytes > max {settings.max_upload_size_bytes} bytes)",
        )

    if is_denylisted(mime_type, filename):
        return UploadResponseItem(
            document_id=None,
            filename=filename,
            status="failed",
            error=f"file type not allowed: {mime_type}",
        )

    sha256_hash = sha256_bytes(data)

    with session_scope() as session:
        existing = session.query(Document).filter_by(sha256_hash=sha256_hash).one_or_none()
        if existing is not None:
            logger.info("ingest.duplicate", filename=filename, document_id=str(existing.document_id))
            return UploadResponseItem(
                document_id=existing.document_id, filename=filename, status=existing.status, duplicate=True
            )

    document_id = uuid.uuid4()
    parseable = is_parseable(mime_type, filename)
    storage_path = f"{document_id}/{sanitize_relative_path(filename)}"

    storage_client = get_storage_client()
    storage_client.upload_bytes(storage_path, data, content_type=mime_type)

    try:
        with session_scope() as session:
            doc = Document(
                document_id=document_id,
                filename=filename,
                sha256_hash=sha256_hash,
                mime_type=mime_type,
                file_size_bytes=size,
                storage_path=storage_path,
                status="uploaded",
                parseable=parseable,
            )
            session.add(doc)
            session.add(PipelineEvent(document_id=document_id, stage="uploaded", status="success"))
    except IntegrityError:
        # Lost a race with a concurrent upload of the same content.
        with session_scope() as session:
            existing = session.query(Document).filter_by(sha256_hash=sha256_hash).one()
            return UploadResponseItem(
                document_id=existing.document_id, filename=filename, status=existing.status, duplicate=True
            )

    publish_event(
        "document.uploaded",
        UploadedEvent(document_id=document_id, filename=filename, mime_type=mime_type, storage_path=storage_path),
    )

    logger.info("ingest.uploaded", filename=filename, document_id=str(document_id), mime_type=mime_type, parseable=parseable)
    return UploadResponseItem(document_id=document_id, filename=filename, status="uploaded", duplicate=False)
