import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from app.core.config import settings

def setup_logger(name: str, log_file: str, level=logging.INFO):
    """Function to setup as many loggers as you want"""
    
    formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )

    file_path = Path(settings.LOGS_DIR) / log_file
    file_handler = RotatingFileHandler(file_path, maxBytes=10*1024*1024, backupCount=5)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler(sys.stdout)
    stream_handler.setFormatter(formatter)

    logger = logging.getLogger(name)
    logger.setLevel(level)
    
    if not logger.handlers:
        logger.addHandler(file_handler)
        logger.addHandler(stream_handler)

    return logger

# Pre-configure common loggers
orchestrator_logger = setup_logger("orchestrator", "orchestrator.log")
api_logger = setup_logger("api", "api.log")
ingestion_logger = setup_logger("ingestion", "ingestion.log")
page_intelligence_logger = setup_logger("page_intelligence", "page_intelligence.log")
extraction_logger = setup_logger("extraction", "extraction.log")
dom_logger = setup_logger("dom", "dom.log")
knowledge_logger = setup_logger("knowledge", "knowledge.log")
entities_logger = setup_logger("entities", "entities.log")
relationships_logger = setup_logger("relationships", "relationships.log")
graph_logger = setup_logger("graph", "graph.log")
retrieval_logger = setup_logger("retrieval", "retrieval.log")
assistant_logger = setup_logger("assistant", "assistant.log")
