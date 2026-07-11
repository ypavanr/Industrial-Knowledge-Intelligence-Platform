"""Normalized parsed-document JSON contract, written to MinIO by the Parser
(and later merged with OCR output). Downstream stages (classification,
metadata extraction, and future chunking/embeddings) read this shape rather
than re-parsing source files.
"""
import uuid

from pydantic import BaseModel


class ParsedTable(BaseModel):
    page: int | None = None
    index: int
    rows: list[list[str]]


class ParsedImage(BaseModel):
    page: int | None = None
    index: int
    width: int | None = None
    height: int | None = None
    format: str | None = None


class ParsedPageText(BaseModel):
    page: int
    text: str


class ParsedHeading(BaseModel):
    level: int
    text: str
    page: int | None = None


class OcrPageResult(BaseModel):
    page: int
    text: str
    confidence: float


class ParsedDocument(BaseModel):
    document_id: uuid.UUID
    filename: str
    text: str
    tables: list[ParsedTable] = []
    images: list[ParsedImage] = []
    pages: int
    requires_ocr: bool
    page_texts: list[ParsedPageText] = []
    hierarchy: list[ParsedHeading] = []
    parser: str  # which library/parser produced this
    # Populated by the OCR worker once it processes a requires_ocr=True document
    # (the same MinIO artifact is updated in place, not duplicated).
    ocr_applied: bool = False
    ocr_pages: list[OcrPageResult] = []
