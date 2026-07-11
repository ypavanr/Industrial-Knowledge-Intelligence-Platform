"""Queue event payload contracts.

Every event is a small pointer (document_id + a bit of routing context), not
a bulk payload — consumers read whatever they need from Postgres/MinIO. This
keeps events cheap and lets new workers subscribe to an existing event without
upstream services knowing they exist.
"""
import uuid

from pydantic import BaseModel


class UploadedEvent(BaseModel):
    document_id: uuid.UUID
    filename: str
    mime_type: str
    storage_path: str


class ParsedEvent(BaseModel):
    document_id: uuid.UUID
    parsed_json_path: str  # MinIO key of normalized parsed JSON


class NeedsOcrEvent(BaseModel):
    document_id: uuid.UUID
    storage_path: str
    mime_type: str


class OcrCompleteEvent(BaseModel):
    document_id: uuid.UUID
    parsed_json_path: str


class ClassifiedEvent(BaseModel):
    document_id: uuid.UUID
    classification: str
    confidence: float


class MetadataExtractedEvent(BaseModel):
    document_id: uuid.UUID
