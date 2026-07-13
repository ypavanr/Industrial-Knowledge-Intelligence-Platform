from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, Field

class KeywordMatch(BaseModel):
    keyword: str
    weight: int
    count: int

class FileMetadata(BaseModel):
    extension: str
    mime_type: str
    size_mb: float
    page_count: Optional[int]
    page_count_estimated: bool = False
    encrypted: bool = False
    creation_date: Optional[str] = None
    modification_date: Optional[str] = None

class DocumentAnalysis(BaseModel):
    scanned: bool
    ocr_required: bool
    contains_tables: bool
    contains_images: bool
    contains_vector_graphics: bool
    table_density: float
    drawing_density: float
    language: str
    content_sample_source: str

class ComplexityScore(BaseModel):
    score: int
    level: str
    formula_version: str

class RoutingResult(BaseModel):
    document_id: UUID
    document_type: str
    confidence: float
    classification_method: str
    requires_llm_classification: bool
    matched_keywords: List[KeywordMatch] = Field(default_factory=list)
    recommended_pipeline: str
    file: FileMetadata
    analysis: DocumentAnalysis
    complexity: ComplexityScore
    routed_at: datetime = Field(default_factory=datetime.utcnow)

class DocumentRoutedEvent(BaseModel):
    document_id: UUID
    routing_result: RoutingResult
