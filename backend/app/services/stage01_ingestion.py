import time
import hashlib
import fitz
import os
import shutil
import logging
from app.utils.io import save_stage_output
from app.core.config import settings

logger = logging.getLogger("ingestion")

def execute_stage_1(document_id: str, file_path: str) -> str:
    """
    Executes Stage 1: Document Ingestion
    Returns the document_id
    """
    start_time = time.time()
    logger.info(f"Starting Stage 1: Ingestion for {file_path}")
    
    # 1. Read file and generate hash
    with open(file_path, "rb") as f:
        pdf_bytes = f.read()
    
    document_hash = hashlib.sha256(pdf_bytes).hexdigest()
    if not document_id:
        document_id = document_hash[:12]
    
    # Ensure document directory exists in outputs
    raw_dir = os.path.join(settings.OUTPUTS_DIR, document_id, "raw")
    os.makedirs(raw_dir, exist_ok=True)
    
    # Copy original file to the raw directory for persistence
    persistent_file_path = os.path.join(raw_dir, os.path.basename(file_path))
    if file_path != persistent_file_path:
        shutil.copy2(file_path, persistent_file_path)
    
    # 2. Extract Document Metadata
    doc = fitz.open(persistent_file_path)
    page_count = len(doc)
    metadata = doc.metadata
    
    document_profile = {
        "document": {
            "document_id": document_id,
            "filename": os.path.basename(file_path),
            "pages": page_count,
            "metadata": metadata
        },
        "pages": []
    }
    
    # 3. Analyze each page for basic stats and routing
    for page_number in range(page_count):
        page = doc.load_page(page_number)
        
        text = page.get_text()
        images = page.get_images(full=True)
        drawings = page.get_drawings()
        
        page_info = {
            "page": page_number + 1,
            "text_length": len(text),
            "word_count": len(text.split()),
            "image_count": len(images),
            "vector_objects": len(drawings)
        }
        
        routes = []
        if page_info["text_length"] > 300:
            routes.append("native_text")
        if page_info["image_count"] > 0:
            routes.append("image_analysis")
        if page_info["vector_objects"] > 100:
            routes.append("diagram_analysis")
            
        page_info["route"] = routes
        document_profile["pages"].append(page_info)
        
    doc.close()
    
    # 4. Save Outputs
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_1_ingestion",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_1_ingestion",
        data=document_profile,
        filename="document_profile.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 1: Ingestion for {document_id} in {execution_time:.2f}s")
    
    return document_id, persistent_file_path
