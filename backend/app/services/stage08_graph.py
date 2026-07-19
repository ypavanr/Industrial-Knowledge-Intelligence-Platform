import time
import logging
import os
from typing import Dict, Any, List
from app.utils.io import save_stage_output, load_stage_output, get_stage_output_dir
from app.interfaces.graph_db import GraphDBInterface

logger = logging.getLogger("graph")

def sanitize_label(label: str) -> str:
    clean = "".join([c for c in label if c.isalnum() or c == "_"])
    return clean if clean else "Entity"

def generate_constraints(graph_db: GraphDBInterface):
    graph_db.execute_query("CREATE CONSTRAINT IF NOT EXISTS FOR (e:Entity) REQUIRE e.id IS UNIQUE;")
    graph_db.execute_query("CREATE CONSTRAINT IF NOT EXISTS FOR (d:Document) REQUIRE d.id IS UNIQUE;")

def merge_document(doc_id: str, graph_db: GraphDBInterface):
    q = "MERGE (d:Document {id: $doc_id})"
    graph_db.execute_query(q, {"doc_id": doc_id})

def merge_entity(entity: Dict[str, Any], doc_id: str, graph_db: GraphDBInterface):
    ent_id = entity["id"]
    ent_type = sanitize_label(entity["type"])
    name = entity["name"]
    desc = entity.get("description", "")
    page = entity.get("page", 0)
    
    q_node = f"""
    MERGE (e:Entity {{id: $id}})
    SET e:{ent_type}, e.name = $name, e.description = $desc, e.page = $page
    """
    graph_db.execute_query(q_node, {"id": ent_id, "name": name, "desc": desc, "page": page})
    
    q_link = """
    MATCH (d:Document {id: $doc_id})
    MATCH (e:Entity {id: $id})
    MERGE (e)-[:EXTRACTED_FROM]->(d)
    """
    graph_db.execute_query(q_link, {"doc_id": doc_id, "id": ent_id})

def merge_relationship(rel: Dict[str, Any], graph_db: GraphDBInterface):
    src_id = rel["source_id"]
    tgt_id = rel["target_id"]
    rel_type = sanitize_label(rel["relationship_type"]).upper()
    evidence = rel.get("evidence", "")
    
    q_rel = f"""
    MATCH (s:Entity {{id: $src_id}})
    MATCH (t:Entity {{id: $tgt_id}})
    MERGE (s)-[r:{rel_type}]->(t)
    SET r.evidence = $evidence
    """
    graph_db.execute_query(q_rel, {"src_id": src_id, "tgt_id": tgt_id, "evidence": evidence})

def execute_stage_8(document_id: str) -> None:
    """
    Executes Stage 8: Neo4j Graph Builder
    """
    start_time = time.time()
    logger.info(f"Starting Stage 8: Graph Builder for {document_id}")
    
    entities_data = load_stage_output(document_id, "stage_6_entities", "entities.json")
    relationships_data = load_stage_output(document_id, "stage_7_relationships", "relationships.json")
    
    entities = entities_data.get("entities", [])
    relationships = relationships_data.get("relationships", [])
    
    graph_db = GraphDBInterface()
    
    generate_constraints(graph_db)
    merge_document(document_id, graph_db)
    
    for ent in entities:
        merge_entity(ent, document_id, graph_db)
        
    for rel in relationships:
        merge_relationship(rel, graph_db)
        
    graph_db.close()
    
    # Write Cypher Export File
    stage_dir = get_stage_output_dir(document_id, "stage_8_graph")
    cypher_path = os.path.join(stage_dir, "cypher_export.cypher")
    
    with open(cypher_path, "w", encoding="utf-8") as f:
        for stmt in graph_db.cypher_statements:
            f.write(stmt + ";\n\n")
            
    stats = {
        "document_id": document_id,
        "nodes_processed": len(entities) + 1,
        "relationships_processed": len(relationships) + len(entities),
        "cypher_statements_generated": len(graph_db.cypher_statements),
        "dry_run_mode": graph_db.dry_run
    }

    # Save Output
    execution_time = time.time() - start_time
    execution_metadata = {
        "stage": "stage_8_graph",
        "execution_time_seconds": execution_time,
        "status": "completed",
        "document_id": document_id
    }
    
    save_stage_output(
        document_id=document_id,
        stage_name="stage_8_graph",
        data=stats,
        filename="graph_statistics.json",
        metadata=execution_metadata
    )
    
    logger.info(f"Completed Stage 8: Graph Builder for {document_id} in {execution_time:.2f}s")
