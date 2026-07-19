import asyncio
import os
import shutil
import uuid
import json
import logging
from unittest.mock import patch
from app.services.orchestrator import run_pipeline
from app.core.config import settings
from app.database import engine, Base

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_pipeline")

# Initialize DB
Base.metadata.create_all(bind=engine)

DATASET_DIRS = [
    "../dataset",
    "../gas_pipeline",
    "../motor_docs"
]

def mock_docling_extract(file_path):
    return {"data": [{"pages": [{"page_no": 1, "elements": []}]}]}

def mock_qwen_extract(file_path):
    return {"pages": [{"page": 1, "visual_elements": [], "diagram_details": {}}]}

def mock_llm_generate_json(self, prompt):
    if "extract industrial entities" in prompt.lower():
        return {
            "entities": [
                {
                    "type": "Motor",
                    "name": "AC Induction Motor",
                    "aliases": ["AC Motor"],
                    "description": "Main drive motor",
                    "confidence": 0.95
                },
                {
                    "type": "Pump",
                    "name": "Centrifugal Pump",
                    "aliases": ["Pump"],
                    "description": "Cooling pump",
                    "confidence": 0.92
                }
            ]
        }
    elif "relationships between the provided entities" in prompt.lower():
        return {
            "relationships": [
                {
                    "source_id": "ENT_MOCK_1",  # We can't know the exact hash here, but the extraction logic uses IDs from the list provided in the prompt.
                    "target_id": "ENT_MOCK_2",
                    "relationship_type": "CONNECTED_TO",
                    "confidence": 0.9,
                    "evidence": "Connected for cooling."
                }
            ]
        }
    elif "expert industrial engineering ai. analyze" in prompt.lower():
        return {
            "summary": "This section describes the equipment specifications.",
            "purpose": "Provide technical specs.",
            "section_type": "Specs",
            "semantic_tags": ["Specs", "Equipment"],
            "is_procedural": False,
            "is_descriptive": True,
            "has_warning": False,
            "has_troubleshooting": False,
            "has_installation": False,
            "has_maintenance": False,
            "has_safety": False,
            "confidence": 0.99
        }
    return {}

def mock_llm_generate(self, prompt):
    return "This is a mocked LLM response for testing purposes."

def mock_embed(self, text):
    return [0.1] * self.dim

async def run_tests():
    logger.info("Starting Mocked E2E Pipeline Test...")
    
    # Select one file from each dir
    test_files = []
    for d in DATASET_DIRS:
        if os.path.exists(d):
            files = [f for f in os.listdir(d) if f.endswith(".pdf")]
            if files:
                test_files.append(os.path.join(d, files[0]))
                
    if not test_files:
        logger.error("No test files found in dataset directories.")
        return
        
    logger.info(f"Selected test files: {test_files}")
    
    upload_dir = os.path.join(settings.OUTPUTS_DIR, "uploads")
    os.makedirs(upload_dir, exist_ok=True)
    
    # Patch external dependencies
    with patch('app.interfaces.docling_client.DoclingClient.extract_document', side_effect=mock_docling_extract), \
         patch('app.interfaces.qwen_client.QwenClient.analyze_image', side_effect=mock_qwen_extract), \
         patch('app.interfaces.llm.LLMInterface.generate_json', autospec=True, side_effect=mock_llm_generate_json), \
         patch('app.interfaces.llm.LLMInterface.generate', autospec=True, side_effect=mock_llm_generate), \
         patch('app.interfaces.vector_db.EmbeddingInterface.generate_embedding', autospec=True, side_effect=mock_embed):
         
        # In order for the relationships mock to work correctly, we need to inspect the prompt in generate_json 
        # and extract the actual IDs generated in stage 6, but for a simple mock, we'll override the extract_relationships 
        # function entirely to avoid complexity with hashed IDs.
        
        original_extract_relationships = None
        from app.services.stage07_relationships import extract_relationships
        original_extract_relationships = extract_relationships
        
        def mocked_extract_relationships(section, entities, llm):
            if len(entities) >= 2:
                return [{
                    "source_id": entities[0]["id"],
                    "target_id": entities[1]["id"],
                    "relationship_type": "CONNECTED_TO",
                    "confidence": 0.95,
                    "evidence": "Mocked relationship evidence."
                }]
            return []
            
        with patch('app.services.stage07_relationships.extract_relationships', side_effect=mocked_extract_relationships):
            for file_path in test_files:
                doc_id = f"TEST_{str(uuid.uuid4())[:8]}"
                dest_path = os.path.join(upload_dir, f"{doc_id}.pdf")
                shutil.copy2(file_path, dest_path)
                
                logger.info(f"Running pipeline for {doc_id} ({os.path.basename(file_path)})")
                await run_pipeline(doc_id, dest_path)
                logger.info(f"Pipeline completed for {doc_id}")

if __name__ == "__main__":
    asyncio.run(run_tests())
