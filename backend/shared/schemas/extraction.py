from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

class OCREscalation(BaseModel):
    page: int
    escalated_to: str
    reason: str

class TableOutput(BaseModel):
    page: int
    tool: str
    rows: int
    columns: int
    structure: List[Any]

class EntityOutput(BaseModel):
    type: str
    value: str
    source: str
    confidence: float

class ValidationFlags(BaseModel):
    low_confidence_pages: List[int] = Field(default_factory=list)
    line_item_sum_mismatch: bool = False

class ExtractionData(BaseModel):
    text: str
    ocr_used: bool
    ocr_engine: Optional[str] = None
    ocr_escalations: List[OCREscalation] = Field(default_factory=list)
    tables: List[TableOutput] = Field(default_factory=list)
    entities: List[EntityOutput] = Field(default_factory=list)
    validation_flags: ValidationFlags = Field(default_factory=ValidationFlags)

class ExtractionResultSchema(BaseModel):
    document_id: UUID
    document_type: str
    extraction: ExtractionData
    extracted_at: datetime = Field(default_factory=datetime.utcnow)

class DocumentExtractedEvent(BaseModel):
    document_id: UUID
    extraction_result: ExtractionResultSchema
