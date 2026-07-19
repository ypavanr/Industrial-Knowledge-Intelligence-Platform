import time
import logging
import json
from typing import Dict, List, Any
from app.utils.io import save_stage_output, load_stage_output
from app.interfaces.llm import LLMInterface

logger = logging.getLogger("relationships")

def extract_relationships(section: Dict[str, Any], entities_in_section: List[Dict[str, Any]], llm: LLMInterface) -> List[Dict[str, Any]]:
    section_id = section.get("section_id", "UNKNOWN")
    source_text = section.get("source_text", "")
    
    if not source_text.strip() or len(entities_in_section) < 2:
        return []
        
    entity_str = json.dumps([{ "id": e["id"], "name": e["name"], "type": e["type"] } for e in entities_in_section])
    
    prompt = f"""
    You are an industrial relationships AI. Find relationships between the provided entities based on the text.
    Allowed Relationships: CONNECTED_TO, PART_OF, LOCATED_IN, USES, REQUIRES, MEASURES, CONTROLS, OPERATES, POWERED_BY, SUPPLIED_BY, MONITORS, CAUSES, PREVENTS, GENERATES, HAS_PARAMETER, HAS_WARNING, MAINTAINED_BY, INSPECTED_BY, REPLACED_BY, FOLLOWED_BY, PRECEDES, DEPENDS_ON, HAS_PROCEDURE, HAS_STEP.
    
    Entities available:
    {entity_str}
    
    Text:
    '''
    {source_text[:4000]}
    '''
    
    Return ONLY a JSON object with a key 'relationships' containing a list of relationships.
    You MUST use the entity IDs (e.g. ENT00001) for source and target, NOT the names.
    
    Example output format:
    {{
        "relationships": [
            {{
                "source_id": "ENT00001",
                "target_id": "ENT00002",
                "relationship_type": "CONNECTED_TO",
                "confidence": 0.95,
                "evidence": "The motor is connected to the pump."
            }}
        ]
    }}
    """
    
    response_data = llm.generate_json(prompt)
    if not response_data or "relationships" not in response_data:
        logger.error(f"Failed to extract relationships for {section_id}")
        return []
        
    return response_data["relationships"]

def execute_stage_7(document_id: str) -> None:
    """
    Executes Stage 7: Relationship Extraction
    """
    start_time = time.time()
    logger.info(f"Starting Stage 7: Relationship Extraction for {document_id}")
    
    # Load Stage 5 and 6 Outputs
    knowledge_data = load_stage_output(document_id, "stage_5_knowledge", "knowledge_understanding.json")
    entities_data = load_stage_output(document_id, "stage_6_entities", "entities.json")
    
    sections = knowledge_data.get("sections", [])
    all_entities = entities_data.get("entities", [])
    
    llm = LLMInterface()
    all_relationships = []
    rel_counter = 1
    
    # Group entities by section
    entities_by_section = {}
    for e in all_entities:
        sec = e.get("section")
        if sec not in entities_by_section:
            entities_by_section[sec] = []
        entities_by_section[sec].append(e)

    for section in sections:
        sec_id = section.get("section_id")
        ents = entities_by_section.get(sec_id, [])
        
        raw_rels = extract_relationships(section, ents, llm)
        for raw in raw_rels:
            src = raw.get("source_id")
            tgt = raw.get("target_id")
            
            if not src or not tgt:
                continue
                
            rel_id = f"REL{rel_counter:05d}"
            rel_counter += 1
            
            rel = {
                "id": rel_id,
                "source_id": src,
                "target_id": tgt,
                "relationship_type": raw.get("relationship_type", "RELATED_TO"),
                "confidence": float(raw.get("confidence", 0.0)),
                "evidence": raw.get("evidence", ""),
                "page": section.get("page_start", 0),
                "section": sec_id
            }
            all_relationships.append(rel)

    output_data = {
        "document_id": document_id,
        "relationships": all_relationships
    }

    # Save Output
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_7_relationships",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_7_relationships",
        data=output_data,
        filename="relationships.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 7: Relationship Extraction for {document_id} in {execution_time:.2f}s")
