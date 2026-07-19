import time
import logging
import json
import os
import numpy as np
from typing import List, Dict, Any
from app.interfaces.llm import LLMInterface
from app.interfaces.vector_db import EmbeddingInterface
from app.interfaces.graph_db import GraphDBInterface
from app.utils.io import get_stage_output_dir
from app.core.config import settings

logger = logging.getLogger("assistant")

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

class HybridRetriever:
    def __init__(self, document_id: str):
        self.document_id = document_id
        self.chunks = []
        
        # Load Vector DB
        stage_dir = get_stage_output_dir(document_id, "stage_9_vector")
        faiss_path = os.path.join(stage_dir, "faiss_index.bin")
        chunks_path = os.path.join(stage_dir, "chunks_metadata.json")
        
        try:
            if os.path.exists(chunks_path):
                with open(chunks_path, 'r', encoding='utf-8') as f:
                    self.chunks = json.load(f)
        except Exception as e:
            logger.error(f"Error loading chunks: {e}")
            
        if FAISS_AVAILABLE and os.path.exists(faiss_path):
            try:
                self.index = faiss.read_index(faiss_path)
            except Exception as e:
                logger.error(f"FAISS index load error: {e}")
                self.index = None
        else:
            self.index = None
            
        # Graph DB connection
        self.graph_db = GraphDBInterface()

    def vector_search(self, query_emb: List[float], top_k: int = 3) -> List[Dict[str, Any]]:
        if not self.index or not self.chunks:
            return []
            
        vec = np.array([query_emb], dtype='float32')
        if vec.shape[1] == self.index.d:
            distances, indices = self.index.search(vec, top_k)
            results = []
            for idx in indices[0]:
                if 0 <= idx < len(self.chunks):
                    results.append(self.chunks[idx])
            return results
        return []
        
    def graph_search(self, keywords: List[str]) -> str:
        if self.graph_db.dry_run or not self.graph_db.driver or not keywords:
            return ""
            
        regex_pattern = '(?i).*(' + '|'.join(keywords) + ').*'
        q = """
        MATCH (e:Entity)-[r]->(t:Entity)
        WHERE e.name =~ $regex
        RETURN e.name as src, type(r) as rel, t.name as tgt, r.evidence as ev
        LIMIT 5
        """
        try:
            with self.graph_db.driver.session() as session:
                result = session.run(q, {"regex": regex_pattern})
                records = [f"{rec['src']} {rec['rel']} {rec['tgt']} (Evidence: {rec['ev']})" for rec in result]
                return "\n".join(records)
        except Exception as e:
            logger.error(f"Graph Search Error: {e}")
            return ""


class IndustrialAssistant:
    def __init__(self, document_id: str):
        self.llm = LLMInterface()
        self.embedder = EmbeddingInterface()
        self.retriever = HybridRetriever(document_id)
        
    def ask(self, question: str) -> str:
        logger.info(f"User asked: {question}")
        start_time = time.time()
        
        # 1. Embed query
        query_emb = self.embedder.generate_embedding(question)
        
        # 2. Retrieve Vector Context
        vector_results = self.retriever.vector_search(query_emb, top_k=3)
        doc_context = ""
        citations = []
        
        for i, res in enumerate(vector_results):
            text = res.get("text", "")
            sec_id = res.get("section_id", "UNK")
            page = res.get("page", 0)
            doc_context += f"--- Section {sec_id} (Page {page}) ---\n{text}\n"
            citations.append(f"[Section: {sec_id}, Page: {page}]")
            
        # 3. Keyword extraction for Graph
        keywords = [w for w in question.split() if len(w) > 5]
        graph_context = self.retriever.graph_search(keywords)
        
        # 4. Construct Prompt
        prompt = f"""
        You are an Industrial AI Assistant. Use the provided context to answer the user's question.
        If the answer is not in the context, say "I cannot answer this based on the provided documents."
        
        Document Context:
        {doc_context}
        
        Knowledge Graph Context:
        {graph_context}
        
        User Question: {question}
        
        Please provide a detailed, accurate answer.
        """
        
        # 5. Generate Answer
        answer = self.llm.generate(prompt)
        
        # Append Citations
        if citations:
            answer += "\n\n**Sources:**\n" + "\n".join(set(citations))
            
        logger.info(f"Answer generated in {time.time() - start_time:.2f}s")
        return answer
