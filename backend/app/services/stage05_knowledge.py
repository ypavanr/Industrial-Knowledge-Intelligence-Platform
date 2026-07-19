import time
import logging
from typing import Dict, Any, Optional
from app.utils.io import save_stage_output, load_stage_output
from app.interfaces.llm import LLMInterface
from app.core.config import settings

logger = logging.getLogger("knowledge")

def extract_text_from_section(section: Dict[str, Any]) -> str:
    """Extract readable text from all objects within a section."""
    text_blocks = []
    for child in section.get("children", []):
        content = child.get("content", {}).get("text", "")
        if content:
            text_blocks.append(content)
    return "\n".join(text_blocks)

def understand_section(document_id: str, section: Dict[str, Any], llm: LLMInterface) -> Optional[Dict[str, Any]]:
    section_id = section.get("id", "UNKNOWN")
    logger.info(f"Processing section {section_id}")
    
    text = extract_text_from_section(section)
    if not text.strip():
        logger.warning(f"Section {section_id} has no text. Skipping.")
        return None
        
    prompt = f"""
    You are an expert industrial engineering AI. Analyze the following document section.
    
    Document Section Text:
    '''
    {text[:4000]}
    '''
    
    Extract the following information and return ONLY a valid JSON object:
    {{
        "summary": "Brief 2-3 sentence summary of the section",
        "purpose": "What is the intended purpose of this section?",
        "section_type": "One of: Installation, Maintenance, Operation, Troubleshooting, Safety, Descriptive, Specs, Other",
        "semantic_tags": ["tag1", "tag2"],
        "is_procedural": true/false,
        "is_descriptive": true/false,
        "has_warning": true/false,
        "has_troubleshooting": true/false,
        "has_installation": true/false,
        "has_maintenance": true/false,
        "has_safety": true/false,
        "confidence": 0.95
    }}
    """
    
    response_data = llm.generate_json(prompt)
    if not response_data:
        logger.error(f"Failed to generate valid JSON for {section_id}")
        return None
        
    try:
        return {
            "document_id": document_id,
            "section_id": section_id,
            "summary": response_data.get("summary", ""),
            "purpose": response_data.get("purpose", ""),
            "section_type": response_data.get("section_type", "Other"),
            "semantic_tags": response_data.get("semantic_tags", []),
            "is_procedural": bool(response_data.get("is_procedural", False)),
            "is_descriptive": bool(response_data.get("is_descriptive", False)),
            "has_warning": bool(response_data.get("has_warning", False)),
            "has_troubleshooting": bool(response_data.get("has_troubleshooting", False)),
            "has_installation": bool(response_data.get("has_installation", False)),
            "has_maintenance": bool(response_data.get("has_maintenance", False)),
            "has_safety": bool(response_data.get("has_safety", False)),
            "confidence": float(response_data.get("confidence", 0.0)),
            "page_start": section.get("page_start", 0),
            "page_end": section.get("page_end", 0),
            "source_text": text
        }
    except Exception as e:
        logger.error(f"Schema validation error for {section_id}: {e}")
        return None

def execute_stage_5(document_id: str) -> None:
    """
    Executes Stage 5: Knowledge Understanding
    """
    start_time = time.time()
    logger.info(f"Starting Stage 5: Knowledge Understanding for {document_id}")
    
    # Load Stage 4 Output
    document_dom = load_stage_output(document_id, "stage_4_dom", "document_dom.json")
    sections = document_dom.get("sections", [])
    
    llm = LLMInterface() # Default to Ollama, can be configured via settings later
    knowledge_results = []
    
    for section in sections:
        result = understand_section(document_id, section, llm)
        if result:
            knowledge_results.append(result)
            
    output_data = {
        "document_id": document_id,
        "sections": knowledge_results
    }

    # Save Output
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_5_knowledge",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_5_knowledge",
        data=output_data,
        filename="knowledge_understanding.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 5: Knowledge Understanding for {document_id} in {execution_time:.2f}s")
