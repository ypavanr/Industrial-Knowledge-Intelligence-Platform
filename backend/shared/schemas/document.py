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


class MetadataOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    equipment: str | None = None
    asset_id: str | None = None
    machine: str | None = None
    part_number: str | None = None
    vendor: str | None = None
    department: str | None = None
    failure_type: str | None = None
    work_order: str | None = None
    serial_number: str | None = None
    drawing_number: str | None = None
    doc_date: date | None = None
    revision: str | None = None
    technician: str | None = None
    plant: str | None = None
    location: str | None = None
    safety_tags: list[str] | None = None
    quality_tags: list[str] | None = None
    extraction_confidence: float | None = None
    extra_metadata: dict = {}


class DocumentDetail(DocumentSummary):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    sha256_hash: str
    storage_path: str
    classification_confidence: float | None
    pipeline_events: list[PipelineEventOut] = []
    # The ORM relationship is named `doc_metadata` (SQLAlchemy's declarative
    # Base reserves `metadata` for its own MetaData object), but the API
    # shape should just be `metadata`.
    metadata: MetadataOut | None = Field(default=None, validation_alias="doc_metadata")


class StatusResponse(BaseModel):
    document_id: uuid.UUID
    status: str
    stage: str | None = None
    updated_at: datetime | None = None
