"""ORM models for documents, pipeline_events, and metadata tables.

Schema is intentionally denormalized with a JSONB catch-all on `metadata`
so future stages (chunking, embeddings, Neo4j node/edge generation) can read
from these tables without a migration.
"""
import uuid
from datetime import date, datetime

from sqlalchemy import (
    ARRAY,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from shared.db import Base


class Document(Base):
    __tablename__ = "documents"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    filename: Mapped[str] = mapped_column(Text, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False, index=True)
    mime_type: Mapped[str] = mapped_column(Text, nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    status: Mapped[str] = mapped_column(Text, nullable=False, default="uploaded", index=True)
    classification: Mapped[str | None] = mapped_column(Text, nullable=True)
    classification_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    parseable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    pipeline_events: Mapped[list["PipelineEvent"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )
    doc_metadata: Mapped["Metadata | None"] = relationship(
        back_populates="document", uselist=False, cascade="all, delete-orphan"
    )
    document_routing: Mapped["DocumentRouting | None"] = relationship(
        back_populates="document", uselist=False, cascade="all, delete-orphan"
    )
    extraction_result: Mapped["ExtractionResult | None"] = relationship(
        back_populates="document", uselist=False, cascade="all, delete-orphan"
    )


class PipelineEvent(Base):
    """Audit trail per document across the async pipeline.

    Unlike documents.status (a single point-in-time value), this table
    preserves the full history so multi-stage failures stay debuggable.
    """

    __tablename__ = "pipeline_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False, index=True
    )
    stage: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship(back_populates="pipeline_events")


class Metadata(Base):
    __tablename__ = "metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.document_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    equipment: Mapped[str | None] = mapped_column(Text, nullable=True)
    asset_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    machine: Mapped[str | None] = mapped_column(Text, nullable=True)
    part_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    vendor: Mapped[str | None] = mapped_column(Text, nullable=True)
    department: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    work_order: Mapped[str | None] = mapped_column(Text, nullable=True)
    serial_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    drawing_number: Mapped[str | None] = mapped_column(Text, nullable=True)
    doc_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    revision: Mapped[str | None] = mapped_column(Text, nullable=True)
    technician: Mapped[str | None] = mapped_column(Text, nullable=True)
    plant: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(Text, nullable=True)
    safety_tags: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    quality_tags: Mapped[list[str] | None] = mapped_column(ARRAY(Text), nullable=True)
    extraction_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    extra_metadata: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship(back_populates="doc_metadata")


class DocumentRouting(Base):
    """Routing decisions from the Document Intelligence Router."""

    __tablename__ = "document_routing"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), primary_key=True
    )
    document_type: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    classification_method: Mapped[str] = mapped_column(Text, nullable=False)
    requires_llm_classification: Mapped[bool] = mapped_column(Boolean, nullable=False)
    recommended_pipeline: Mapped[str] = mapped_column(Text, nullable=False)
    routing_result: Mapped[dict] = mapped_column(JSONB, nullable=False)
    routed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship(back_populates="document_routing")


class ExtractionResult(Base):
    """Extraction results from the Extraction Stage."""

    __tablename__ = "extraction_results"

    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("documents.document_id", ondelete="CASCADE"), primary_key=True
    )
    document_type: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    tables: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    entities: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    ocr_engine_log: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    validation_flags: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    low_confidence: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    document: Mapped["Document"] = relationship(back_populates="extraction_result")

