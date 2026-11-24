from typing import List, Dict, Any, Optional
from app.config import TOP_K_RETRIEVAL, RELEVANCE_THRESHOLD
from app.ai.embedding_service import embedding_service
from app.rag.vector_store import vector_store

class Retriever:
    def __init__(self, default_top_k: int = TOP_K_RETRIEVAL, threshold: float = RELEVANCE_THRESHOLD):
        self.default_top_k = default_top_k
        self.threshold = threshold

    def retrieve(
        self,
        query: str,
        top_k: Optional[int] = None,
        document_id: Optional[str] = None,
        enforce_threshold: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Embed user query, search ChromaDB, evaluate relevance against threshold,
        and deduplicate retrieved chunks.
        """
        clean_query = query.strip()
        if not clean_query:
            return []

        k = top_k or self.default_top_k
        
        # 1. Generate query embedding
        try:
            q_emb = embedding_service.get_query_embedding(clean_query)
            if not q_emb:
                return []
        except Exception as e:
            print(f"Retriever warning: Embedding failed: {e}")
            return []

        # 2. Search ChromaDB
        raw_results = vector_store.query_similar(
            query_embedding=q_emb,
            top_k=k * 2,  # retrieve extra for deduplication & thresholding
            document_id=document_id
        )

        if not raw_results:
            return []

        # 3. Filter by relevance threshold and deduplicate content
        filtered_results = []
        seen_texts = set()

        for res in raw_results:
            score = res.get("relevance_score", 0.0)
            if enforce_threshold and score < self.threshold:
                continue

            # Deduplicate similar chunk text
            snippet_key = res.get("content", "")[:120].strip()
            if snippet_key in seen_texts:
                continue
            seen_texts.add(snippet_key)

            filtered_results.append(res)
            if len(filtered_results) >= k:
                break

        return filtered_results

retriever = Retriever()
