from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import logging

from app.services.stage10_assistant import IndustrialAssistant

logger = logging.getLogger("api")
router = APIRouter()

class QueryRequest(BaseModel):
    document_id: str
    query: str

class QueryResponse(BaseModel):
    answer: str

@router.post("/query", response_model=QueryResponse)
def query_assistant(request: QueryRequest):
    """
    Query the Hybrid RAG Assistant for a specific document.
    """
    logger.info(f"Received query for doc {request.document_id}: {request.query}")
    
    try:
        assistant = IndustrialAssistant(request.document_id)
        answer = assistant.ask(request.query)
        return {"answer": answer}
    except Exception as e:
        logger.error(f"Assistant query failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
