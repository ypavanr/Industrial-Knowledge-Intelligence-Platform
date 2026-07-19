import os
import json
import time
from typing import Any
from app.core.config import settings

def get_stage_output_dir(document_id: str, stage_name: str) -> str:
    """Gets the output directory for a specific stage of a document, creating it if necessary."""
    stage_dir = os.path.join(settings.OUTPUTS_DIR, document_id, stage_name)
    os.makedirs(stage_dir, exist_ok=True)
    return stage_dir

def save_stage_output(
    document_id: str, 
    stage_name: str, 
    data: Any, 
    filename: str, 
    metadata: dict = None
):
    """Saves the output of a stage (JSON and execution metadata)."""
    stage_dir = get_stage_output_dir(document_id, stage_name)
    
    # Save main data
    output_path = os.path.join(stage_dir, filename)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
        
    # Save execution metadata if provided
    if metadata:
        meta_path = os.path.join(stage_dir, "execution_metadata.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=4)
            
    return output_path

def load_stage_output(document_id: str, stage_name: str, filename: str) -> Any:
    """Loads the output JSON from a previous stage."""
    filepath = os.path.join(settings.OUTPUTS_DIR, document_id, stage_name, filename)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Output file not found: {filepath}")
        
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)
