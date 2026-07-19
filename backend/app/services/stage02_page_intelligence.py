import fitz
import time
import logging
from typing import Dict, List
from app.utils.io import save_stage_output, load_stage_output

logger = logging.getLogger("page_intelligence")

def analyze_page(page: fitz.Page) -> Dict:
    """
    Analyze a page and collect lightweight metrics.
    """
    # ---------- TEXT ----------
    text = page.get_text("text")
    text_length = len(text.strip())

    # ---------- IMAGES ----------
    images = page.get_images(full=True)
    image_count = len(images)

    # ---------- VECTOR DRAWINGS ----------
    drawings = page.get_drawings()
    vector_count = len(drawings)

    # ---------- PAGE SIZE ----------
    rect = page.rect

    metrics = {
        "text_length": text_length,
        "image_count": image_count,
        "vector_count": vector_count,
        "page_width": rect.width,
        "page_height": rect.height
    }

    characteristics = {
        "native_pdf": text_length > 20,
        "scanned": text_length <= 20 and image_count > 0,
        "contains_text": text_length > 0,
        "contains_table": False,          # Placeholder for advanced extraction
        "contains_diagram": vector_count > 100
    }

    return {
        "metrics": metrics,
        "characteristics": characteristics
    }

def determine_tasks(characteristics: Dict) -> List[Dict]:
    tasks = []

    if characteristics["contains_text"] or characteristics["scanned"]:
        tasks.append({
            "name": "text_extraction",
            "priority": 1,
            "confidence": 0.99
        })

    if characteristics["contains_table"]:
        tasks.append({
            "name": "table_extraction",
            "priority": 2,
            "confidence": 0.95
        })

    if characteristics["contains_diagram"]:
        tasks.append({
            "name": "diagram_understanding",
            "priority": 3,
            "confidence": 0.90
        })

    return tasks

def execute_stage_2(document_id: str, file_path: str) -> None:
    """
    Executes Stage 2: Page Intelligence
    """
    start_time = time.time()
    logger.info(f"Starting Stage 2: Page Intelligence for {document_id}")
    
    doc = fitz.open(file_path)
    page_intelligence = []
    
    for page_number in range(len(doc)):
        page = doc.load_page(page_number)
        analysis = analyze_page(page)
        tasks = determine_tasks(analysis["characteristics"])
        
        page_data = {
            "page": page_number + 1,
            "metrics": analysis["metrics"],
            "characteristics": analysis["characteristics"],
            "tasks": tasks
        }
        page_intelligence.append(page_data)
        
    doc.close()

    # Save Output
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_2_page_intelligence",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_2_page_intelligence",
        data=page_intelligence,
        filename="page_intelligence.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 2: Page Intelligence for {document_id} in {execution_time:.2f}s")
