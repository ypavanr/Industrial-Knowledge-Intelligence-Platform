import logging
from typing import Dict, Any, List
from app.core.config import settings

logger = logging.getLogger("graph")

try:
    from neo4j import GraphDatabase
    NEO4J_AVAILABLE = True
except ImportError:
    NEO4J_AVAILABLE = False
    logger.warning("neo4j python package not installed. Running in dry-run mode.")

class GraphDBInterface:
    def __init__(self, uri: str = settings.NEO4J_URI, user: str = settings.NEO4J_USER, password: str = settings.NEO4J_PASSWORD, dry_run: bool = not NEO4J_AVAILABLE):
        self.dry_run = dry_run
        self.cypher_statements: List[str] = []
        self.driver = None
        
        if not dry_run:
            try:
                self.driver = GraphDatabase.driver(uri, auth=(user, password))
                self.driver.verify_connectivity()
                logger.info("Successfully connected to Neo4j.")
            except Exception as e:
                logger.error(f"Failed to connect to Neo4j: {e}")
                logger.info("Falling back to dry_run mode.")
                self.dry_run = True
                self.driver = None
                
    def execute_query(self, query: str, parameters: Dict[str, Any] = None):
        """
        Executes a Cypher query or saves it if in dry_run mode.
        Also substitutes simple string parameters for Cypher export.
        """
        # Save substituted query for export
        export_query = query
        if parameters:
            for k, v in parameters.items():
                if isinstance(v, str):
                    escaped_v = v.replace("'", "\\'")
                    export_query = export_query.replace(f"${k}", f"'{escaped_v}'")
                else:
                    export_query = export_query.replace(f"${k}", str(v))
                    
        self.cypher_statements.append(export_query.strip())
        
        if not self.dry_run and self.driver:
            try:
                with self.driver.session() as session:
                    session.run(query, parameters)
            except Exception as e:
                logger.error(f"Neo4j Execution Error: {e}")

    def close(self):
        if not self.dry_run and self.driver:
            self.driver.close()
