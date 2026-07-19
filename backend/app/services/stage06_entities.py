import time
import logging
import json
import hashlib
from typing import Dict, List, Any
from app.utils.io import save_stage_output, load_stage_output
from app.interfaces.llm import LLMInterface

logger = logging.getLogger("entities")

def extract_entities(section: Dict[str, Any], llm: LLMInterface) -> List[Dict[str, Any]]:
    section_id = section.get("section_id", "UNKNOWN")
    source_text = section.get("source_text", "")
    
    if not source_text.strip():
        return []
        
    prompt = f"""
    You are an industrial data extraction AI. Extract industrial entities from this text.
    Allowed Entity Types: Equipment, Machine, Motor, Pump, Valve, Sensor, Controller, PLC, Part Number, Model Number, Manufacturer, Location, Component, Tool, Safety Equipment, Warning, Hazard, Chemical, Material, Person Role, Department, Measurement, Pressure, Temperature, Voltage, Current, Flow Rate, Torque, Time, Procedure Step, Document Reference, Standard, Regulation.
    
    Text:
    '''
    {source_text[:4000]}
    '''
    
    Return ONLY a JSON object with a key 'entities' containing a list of extracted entities.
    Example output format:
    {{
        "entities": [
            {{
                "type": "Motor",
                "name": "AC Induction Motor",
                "aliases": ["AC Motor"],
                "description": "Main drive motor",
                "confidence": 0.95
            }}
        ]
    }}
    """
    
    response_data = llm.generate_json(prompt)
    if not response_data or "entities" not in response_data:
        logger.error(f"Failed to extract entities for {section_id}")
        return []
        
    return response_data["entities"]

def execute_stage_6(document_id: str) -> None:
    """
    Executes Stage 6: Entity Extraction
    """
    start_time = time.time()
    logger.info(f"Starting Stage 6: Entity Extraction for {document_id}")
    
    # Load Stage 5 Output
    knowledge_data = load_stage_output(document_id, "stage_5_knowledge", "knowledge_understanding.json")
    sections = knowledge_data.get("sections", [])
    
    llm = LLMInterface()
    all_entities = []
    entity_counter = 1
    entity_map = {}
    
    for section in sections:
        raw_entities = extract_entities(section, llm)
        for raw in raw_entities:
            name = raw.get("name", "").strip()
            if not name:
                continue
                
            name_key = name.lower()
            if name_key in entity_map:
                continue
                
            # Create a deterministic ID based on name and type for cross-document deduplication
            ent_type = raw.get("type", "Unknown")
            hash_input = f"{ent_type.lower()}_{name_key}".encode('utf-8')
            ent_id = f"ENT_{hashlib.sha256(hash_input).hexdigest()[:12].upper()}"
            
            ent = {
                "id": ent_id,
                "type": ent_type,
                "name": name,
                "aliases": raw.get("aliases", []),
                "description": raw.get("description", ""),
                "page": section.get("page_start", 0),
                "section": section.get("section_id", "UNKNOWN"),
                "confidence": float(raw.get("confidence", 0.0)),
                "source_text": section.get("source_text", "")
            }
            all_entities.append(ent)
            entity_map[name_key] = ent

    output_data = {
        "document_id": document_id,
        "entities": all_entities
    }

    # Save Output
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_6_entities",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_6_entities",
        data=output_data,
        filename="entities.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 6: Entity Extraction for {document_id} in {execution_time:.2f}s")
