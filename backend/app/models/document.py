import datetime
import enum
from sqlalchemy import Column, String, DateTime, JSON, Integer
from app.database import Base

class ProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, index=True)
    filename = Column(String, index=True)
    status = Column(String, default=ProcessingStatus.PENDING)
    current_stage = Column(Integer, default=0)
    error_message = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    stage_statuses = Column(JSON, default=lambda: {
        f"stage_{i}": {"status": "pending", "started_at": None, "completed_at": None, "error": None}
        for i in range(1, 11)
    })
