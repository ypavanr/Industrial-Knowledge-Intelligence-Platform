import logging
import time
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.document import Document, ProcessingStatus

from app.services.stage01_ingestion import execute_stage_1
from app.services.stage02_page_intelligence import execute_stage_2
from app.services.stage03_extraction import execute_stage_3
from app.services.stage04_dom import execute_stage_4
from app.services.stage05_knowledge import execute_stage_5
from app.services.stage06_entities import execute_stage_6
from app.services.stage07_relationships import execute_stage_7
from app.services.stage08_graph import execute_stage_8
from app.services.stage09_vector import execute_stage_9

logger = logging.getLogger("api")

def update_document_status(db: Session, document_id: str, status: ProcessingStatus, current_stage: int = None, error_message: str = None):
    doc = db.query(Document).filter(Document.id == document_id).first()
    if doc:
        doc.status = status
        if current_stage is not None:
            doc.current_stage = current_stage
        if error_message is not None:
            doc.error_message = error_message
        db.commit()

async def run_pipeline(document_id: str, file_path: str):
    """
    Orchestrates the 9-stage processing pipeline for a document.
    Runs asynchronously as a background task.
    """
    logger.info(f"Starting pipeline orchestrator for document {document_id}")
    db = SessionLocal()
    start_time = time.time()
    
    try:
        # Stage 1: Ingestion
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=1)
        execute_stage_1(document_id, file_path)
        
        # Stage 2: Page Intelligence
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=2)
        execute_stage_2(document_id, file_path)
        
        # Stage 3: Extraction
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=3)
        await execute_stage_3(document_id, file_path)
        
        # Stage 4: DOM
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=4)
        execute_stage_4(document_id)
        
        # Stage 5: Knowledge
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=5)
        execute_stage_5(document_id)
        
        # Stage 6: Entities
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=6)
        execute_stage_6(document_id)
        
        # Stage 7: Relationships
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=7)
        execute_stage_7(document_id)
        
        # Stage 8: Graph Builder
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=8)
        execute_stage_8(document_id)
        
        # Stage 9: Vector Embedding
        update_document_status(db, document_id, ProcessingStatus.PROCESSING, current_stage=9)
        execute_stage_9(document_id)
        
        # Mark as completed
        update_document_status(db, document_id, ProcessingStatus.COMPLETED)
        
        execution_time = time.time() - start_time
        logger.info(f"Pipeline completed successfully for {document_id} in {execution_time:.2f}s")
        
    except Exception as e:
        logger.exception(f"Pipeline failed for {document_id} at stage {db.query(Document).filter(Document.id == document_id).first().current_stage}")
        update_document_status(db, document_id, ProcessingStatus.FAILED, error_message=str(e))
    finally:
        db.close()
