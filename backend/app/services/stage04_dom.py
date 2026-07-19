import time
import logging
from typing import Dict, List, Any
from app.utils.io import save_stage_output, load_stage_output

logger = logging.getLogger("dom")

def sort_objects(objects: List[Dict]) -> List[Dict]:
    """Sorts objects by page, reading order, y-coordinate, and x-coordinate."""
    def key(obj):
        bbox = obj.get("bbox", [0, 0, 0, 0])
        metadata = obj.get("metadata", {})
        reading_order = metadata.get("reading_order", 999999)
        return (
            obj["page"],
            reading_order,
            bbox[1],
            bbox[0]
        )
    return sorted(objects, key=key)

def execute_stage_4(document_id: str) -> None:
    """
    Executes Stage 4: Document Structuring (DOM)
    Builds a Document Object Model from standardized extractions.
    """
    start_time = time.time()
    logger.info(f"Starting Stage 4: DOM Structuring for {document_id}")
    
    # Load Stage 3 Output
    standardized_extractions = load_stage_output(document_id, "stage_3_extraction", "standardized_extractions.json")
    
    all_objects = sort_objects(standardized_extractions)
    
    document_title = ""
    for obj in all_objects:
        if obj["category"] == "title":
            document_title = obj["content"].get("text", "")
            break
            
    sections = []
    current_section = {
        "id": "SEC000",
        "title": "ROOT",
        "page_start": 1,
        "page_end": 1,
        "children": []
    }
    
    section_counter = 1
    
    for obj in all_objects:
        if obj["category"] == "heading":
            sections.append(current_section)
            current_section = {
                "id": f"SEC{section_counter:03d}",
                "title": obj["content"].get("text", ""),
                "page_start": obj["page"],
                "page_end": obj["page"],
                "children": []
            }
            section_counter += 1
        else:
            current_section["children"].append(obj)
            current_section["page_end"] = obj["page"]
            
    sections.append(current_section)
    
    document_dom = {
        "document_id": document_id,
        "title": document_title,
        "sections": sections
    }

    # Save Output
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_4_dom",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_4_dom",
        data=document_dom,
        filename="document_dom.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 4: DOM Structuring for {document_id} in {execution_time:.2f}s")
