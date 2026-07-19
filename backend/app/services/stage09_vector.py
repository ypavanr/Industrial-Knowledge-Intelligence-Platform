import time
import logging
import os
from typing import Dict, Any, List
from app.utils.io import save_stage_output, load_stage_output, get_stage_output_dir
from app.interfaces.vector_db import EmbeddingInterface, VectorDBInterface
from app.core.config import settings

logger = logging.getLogger("vector")

def extract_text_from_section(section: Dict[str, Any]) -> str:
    text_blocks = []
    for child in section.get("children", []):
        content = child.get("content", {}).get("text", "")
        if content:
            text_blocks.append(content)
    return "\n".join(text_blocks)

def execute_stage_9(document_id: str) -> None:
    """
    Executes Stage 9: Vector Embedding and Indexing
    """
    start_time = time.time()
    logger.info(f"Starting Stage 9: Vector DB for {document_id}")
    
    # Load Stage 4 (DOM) and Stage 5 (Knowledge)
    dom_data = load_stage_output(document_id, "stage_4_dom", "document_dom.json")
    knowledge_data = load_stage_output(document_id, "stage_5_knowledge", "knowledge_understanding.json")
    
    sections = dom_data.get("sections", [])
    knowledge_sections = {s.get("section_id"): s for s in knowledge_data.get("sections", [])}
    
    embedder = EmbeddingInterface()
    vector_db = VectorDBInterface(dim=embedder.dim)
    
    chunk_counter = 1
    
    for sec in sections:
        sec_id = sec.get("id")
        text = extract_text_from_section(sec)
        
        if not text.strip():
            continue
            
        k_sec = knowledge_sections.get(sec_id, {})
        tags = k_sec.get("semantic_tags", [])
        
        chunk = {
            "chunk_id": f"CHK{chunk_counter:05d}",
            "document_id": document_id,
            "section_id": sec_id,
            "text": text,
            "page": sec.get("page_start", 0),
            "semantic_tags": tags
        }
        
        emb = embedder.generate_embedding(text)
        vector_db.add_chunk(chunk, emb)
        chunk_counter += 1
        
    # Save Output
    stage_dir = get_stage_output_dir(document_id, "stage_9_vector")
    faiss_path = os.path.join(stage_dir, "faiss_index.bin")
    chunks_path = os.path.join(stage_dir, "chunks_metadata.json")
    
    vector_db.save(faiss_path, chunks_path)

    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_9_vector",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id,
        "chunks_generated": len(vector_db.chunks_metadata)
    }
    
    # Save an overview to the standard IO utils for consistency
    save_stage_output(
        document_id=document_id,
        stage_name="stage_9_vector",
        data={"document_id": document_id, "chunks_count": len(vector_db.chunks_metadata)},
        filename="vector_overview.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 9: Vector DB for {document_id} in {execution_time:.2f}s")
