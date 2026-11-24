from typing import List
from app.config import GEMINI_EMBEDDING_MODEL
from app.ai.gemini_service import gemini_service

class EmbeddingService:
    def __init__(self, model_name: str = None):
        self.model_name = model_name or GEMINI_EMBEDDING_MODEL

    def get_query_embedding(self, text: str) -> List[float]:
        """Generate embedding vector for a single query string."""
        clean_text = text.strip()
        if not clean_text:
            return []
        embeddings = self.get_batch_embeddings([clean_text])
        return embeddings[0] if embeddings else []

    def get_batch_embeddings(self, texts: List[str], batch_size: int = 25) -> List[List[float]]:
        """
        Generate embeddings for a list of texts in safe batches.
        Returns list of float vectors.
        """
        if not texts:
            return []
            
        client = gemini_service.get_client()
        all_embeddings = []

        for i in range(0, len(texts), batch_size):
            batch = [t if t.strip() else "empty text" for t in texts[i:i + batch_size]]
            try:
                response = client.models.embed_content(
                    model=self.model_name,
                    contents=batch
                )

                if hasattr(response, "embeddings") and response.embeddings:
                    for emb in response.embeddings:
                        if hasattr(emb, "values"):
                            all_embeddings.append(list(emb.values))
                        elif isinstance(emb, list):
                            all_embeddings.append(emb)
                        elif isinstance(emb, dict) and "values" in emb:
                            all_embeddings.append(emb["values"])
                elif hasattr(response, "embedding") and response.embedding:
                    all_embeddings.append(list(response.embedding.values))
                else:
                    raise ValueError("Unexpected response structure from embed_content")

            except Exception as e:
                raise RuntimeError(f"Embedding Generation Error: {str(e)}")

        return all_embeddings

embedding_service = EmbeddingService()
