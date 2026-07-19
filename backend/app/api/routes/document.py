from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
import shutil
import os
import uuid
import logging

from app.database import get_db
from app.models.document import Document, ProcessingStatus
from app.services.orchestrator import run_pipeline
from app.utils.io import get_stage_output_dir
from app.core.config import settings

logger = logging.getLogger("api")
router = APIRouter()

class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str
    current_stage: int
    error_message: str | None = None
    created_at: str

@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload a document (PDF) and start the 9-stage intelligence pipeline.
    """
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")
        
    # We generate a temporary ID, Stage 1 might update it to SHA256, 
    # but for tracking it's easier to stick to one ID. The reference used SHA256. 
    # We'll use a UUID here for immediate tracking, and pass it down.
    document_id = f"DOC{str(uuid.uuid4())[:8].upper()}"
    
    # Save the uploaded file temporarily
    upload_dir = os.path.join(settings.OUTPUTS_DIR, "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    file_path = os.path.join(upload_dir, f"{document_id}.pdf")
    
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to save file: {e}")
        
    # Create DB entry
    db_doc = Document(
        id=document_id,
        filename=file.filename,
        status=ProcessingStatus.PENDING,
        current_stage=0
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    
    # Start Pipeline
    background_tasks.add_task(run_pipeline, document_id, file_path)
    
    logger.info(f"Accepted upload for {file.filename} -> {document_id}")
    
    return {
        "id": db_doc.id,
        "filename": db_doc.filename,
        "status": db_doc.status,
        "current_stage": db_doc.current_stage,
        "created_at": db_doc.created_at.isoformat()
    }

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document_status(document_id: str, db: Session = Depends(get_db)):
    """
    Get the current processing status of a document.
    """
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
        
    return {
        "id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "current_stage": doc.current_stage,
        "error_message": doc.error_message,
        "created_at": doc.created_at.isoformat()
    }

@router.get("/{document_id}/outputs/{stage}")
def get_document_stage_output(document_id: str, stage: str, filename: str):
    """
    Retrieve intermediate JSON outputs from any stage.
    """
    import json
    
    # Map stage number or name to actual directory name
    # Very basic routing for the demo
    stage_dir = get_stage_output_dir(document_id, stage)
    file_path = os.path.join(stage_dir, filename)
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Output file not found")
        
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to read output: {e}")
