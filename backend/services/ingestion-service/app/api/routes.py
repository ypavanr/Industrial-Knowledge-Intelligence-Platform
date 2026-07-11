import uuid
from datetime import date, datetime, time

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func
from sqlalchemy.orm import Session

from shared.models import Document
from shared.schemas import DocumentDetail, DocumentListResponse, DocumentSummary, StatusResponse, UploadResponseItem

from app.api.deps import get_db
from app.services.ingest import process_upload_batch

router = APIRouter()


@router.post("/upload", response_model=list[UploadResponseItem])
async def upload(files: list[UploadFile] = File(...)) -> list[UploadResponseItem]:
    """Accepts one or more files. Folders and ZIP archives are supported by
    uploading their constituent files in the same request (a browser
    `<input webkitdirectory>` or a `.zip` file both arrive here as one or
    more `UploadFile`s) — ZIPs are recursively extracted server-side."""
    if not files:
        raise HTTPException(status_code=400, detail="no files provided")

    entries: list[tuple[str, bytes]] = []
    for f in files:
        data = await f.read()
        entries.append((f.filename or "unnamed_file", data))

    return process_upload_batch(entries)


@router.get("/documents", response_model=DocumentListResponse)
def list_documents(
    status: str | None = None,
    mime_type: str | None = None,
    classification: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    query = db.query(Document)

    if status:
        query = query.filter(Document.status == status)
    if mime_type:
        query = query.filter(Document.mime_type == mime_type)
    if classification:
        query = query.filter(Document.classification == classification)
    if date_from:
        query = query.filter(Document.uploaded_at >= datetime.combine(date_from, time.min))
    if date_to:
        query = query.filter(Document.uploaded_at <= datetime.combine(date_to, time.max))

    total = query.with_entities(func.count(Document.document_id)).scalar() or 0
    items = (
        query.order_by(Document.uploaded_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return DocumentListResponse(
        total=total,
        page=page,
        page_size=page_size,
        items=[DocumentSummary.model_validate(doc) for doc in items],
    )


@router.get("/document/{document_id}", response_model=DocumentDetail)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> DocumentDetail:
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="document not found")

    detail = DocumentDetail.model_validate(doc)
    detail.pipeline_events.sort(key=lambda e: e.created_at)
    return detail


@router.get("/status/{document_id}", response_model=StatusResponse)
def get_status(document_id: uuid.UUID, db: Session = Depends(get_db)) -> StatusResponse:
    doc = db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status_code=404, detail="document not found")

    latest_event = max(doc.pipeline_events, key=lambda e: e.created_at, default=None)
    return StatusResponse(
        document_id=doc.document_id,
        status=doc.status,
        stage=latest_event.stage if latest_event else None,
        updated_at=latest_event.created_at if latest_event else doc.uploaded_at,
    )
