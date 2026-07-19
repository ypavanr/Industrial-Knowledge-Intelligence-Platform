import logging
import requests
import numpy as np
from typing import List, Dict, Any, Optional
from app.core.config import settings

logger = logging.getLogger("api")

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logger.warning("faiss python package not installed. VectorDB will run in mock mode.")

class EmbeddingInterface:
    def __init__(self, provider: str = "ollama", endpoint: str = "http://localhost:11434/api/embeddings", model: str = "nomic-embed-text", dim: int = 768):
        self.provider = provider
        self.endpoint = endpoint
        self.model = model
        self.dim = dim
        
    def generate_embedding(self, text: str) -> List[float]:
        if self.provider == "ollama":
            payload = {
                "model": self.model,
                "prompt": text
            }
            try:
                response = requests.post(self.endpoint, json=payload, timeout=60)
                response.raise_for_status()
                emb = response.json().get("embedding", [])
                if emb:
                    return emb
            except Exception as e:
                logger.error(f"Embedding Error: {e}")
            return [0.0] * self.dim
        else:
            raise NotImplementedError(f"Provider {self.provider} not supported.")

class VectorDBInterface:
    def __init__(self, dim: int = 768):
        self.dim = dim
        self.chunks_metadata = []
        if FAISS_AVAILABLE:
            self.index = faiss.IndexFlatL2(dim)
        else:
            self.index = None
            
    def add_chunk(self, chunk: Dict[str, Any], embedding: List[float]):
        if FAISS_AVAILABLE and self.index is not None:
            # Ensure correct dimension
            if len(embedding) != self.dim:
                logger.warning(f"Dimension mismatch for {chunk.get('chunk_id')}, fixing...")
                embedding = (embedding + [0.0] * self.dim)[:self.dim]
                
            vec = np.array([embedding], dtype='float32')
            self.index.add(vec)
            
        self.chunks_metadata.append(chunk)
        
    def save(self, index_path: str, metadata_path: str):
        import json
        if FAISS_AVAILABLE and self.index is not None:
            faiss.write_index(self.index, index_path)
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(self.chunks_metadata, f, indent=4)
