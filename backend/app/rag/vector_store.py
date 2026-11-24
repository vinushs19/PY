import chromadb
from typing import List, Dict, Any, Optional
from app.config import CHROMA_PATH

class VectorStore:
    def __init__(self, persist_path: str = None):
        self.persist_path = str(persist_path or CHROMA_PATH)
        self.client = chromadb.PersistentClient(path=self.persist_path)
        self.collection_name = "personal_documents"
        self._get_or_create_collection()

    def _get_or_create_collection(self):
        # We use cosine distance space so distance = 1 - cosine_similarity
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )

    def add_chunks(
        self,
        chunk_ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]]
    ):
        """Add chunks with their precomputed embeddings and metadata into ChromaDB."""
        if not chunk_ids:
            return
            
        # Clean metadata values to ensure they are primitives (str, int, float, bool)
        clean_metadatas = []
        for m in metadatas:
            clean_m = {}
            for k, v in m.items():
                if v is None:
                    continue
                if isinstance(v, (str, int, float, bool)):
                    clean_m[k] = v
                else:
                    clean_m[k] = str(v)
            clean_metadatas.append(clean_m)

        self.collection.add(
            ids=chunk_ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=clean_metadatas
        )

    def query_similar(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Query ChromaDB for the most semantically similar chunks.
        Returns chunks with metadata, snippet, and normalized relevance_score (0.0 to 1.0).
        """
        if self.collection.count() == 0:
            return []

        where_clause = {"document_id": document_id} if document_id else None
        
        # Don't ask for more results than available
        n_results = min(top_k, self.collection.count())
        if n_results == 0:
            return []

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            where=where_clause
        )

        formatted_results = []
        if not results or not results.get("ids") or not results["ids"][0]:
            return []

        ids = results["ids"][0]
        distances = results["distances"][0] if "distances" in results and results["distances"] else [0.0] * len(ids)
        documents = results["documents"][0] if "documents" in results and results["documents"] else [""] * len(ids)
        metadatas = results["metadatas"][0] if "metadatas" in results and results["metadatas"] else [{}] * len(ids)

        for i in range(len(ids)):
            dist = distances[i]
            # In cosine space, similarity = 1 - distance
            relevance = max(0.0, min(1.0, 1.0 - float(dist)))
            
            meta = metadatas[i] or {}
            formatted_results.append({
                "chunk_id": ids[i],
                "document_id": meta.get("document_id"),
                "filename": meta.get("filename", "Unknown Document"),
                "page_number": meta.get("page_number"),
                "section_name": meta.get("section_name"),
                "source_location": meta.get("source_location") or f"Section: {meta.get('section_name') or 'Body'}",
                "content": documents[i],
                "relevance_score": round(relevance, 4),
                "distance": round(float(dist), 4)
            })

        return formatted_results

    def delete_document_chunks(self, document_id: str):
        """Delete all chunks belonging to a document from ChromaDB."""
        try:
            self.collection.delete(where={"document_id": document_id})
        except Exception as e:
            print(f"Warning: Failed to delete chunks from ChromaDB for doc {document_id}: {e}")

    def count(self) -> int:
        return self.collection.count()

vector_store = VectorStore()
