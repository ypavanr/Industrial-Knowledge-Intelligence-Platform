"""API-facing Pydantic schemas."""
import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field


class UploadResponseItem(BaseModel):
    document_id: uuid.UUID | None
    filename: str
    status: str
    duplicate: bool = False
    error: str | None = None


class PipelineEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    stage: str
    status: str
    error_message: str | None
    created_at: datetime


class DocumentSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    document_id: uuid.UUID
    filename: str
    mime_type: str
    file_size_bytes: int
    status: str
    classification: str | None
    parseable: bool
    uploaded_at: datetime


class DocumentListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[DocumentSummary]


class ExtractionResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    extracted_text: str | None = None
    tables: list | None = None
    entities: list | None = None
    validation_flags: dict | None = None
    low_confidence: bool = False
    extracted_at: datetime


class DocumentDetail(DocumentSummary):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    sha256_hash: str
    storage_path: str
    classification_confidence: float | None
    pipeline_events: list[PipelineEventOut] = []
    extraction_result: ExtractionResultOut | None = None


class StatusResponse(BaseModel):
    document_id: uuid.UUID
    status: str
    stage: str | None = None
    updated_at: datetime | None = None
