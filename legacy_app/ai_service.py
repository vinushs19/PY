import os
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types
from app.config import DEFAULT_MODEL, DEFAULT_EMBEDDING_MODEL
from app.database import get_setting

class AIService:
    def __init__(self, api_key: Optional[str] = None):
        self._api_key = api_key

    def get_api_key(self) -> Optional[str]:
        if self._api_key:
            return self._api_key
        # Check DB setting first, then environment variable
        db_key = get_setting("api_key")
        if db_key and db_key.strip():
            return db_key.strip()
        return os.environ.get("GEMINI_API_KEY", "").strip() or None

    def get_client(self) -> genai.Client:
        key = self.get_api_key()
        if not key:
            raise ValueError(
                "Gemini API Key is missing. Please configure your API key in the web interface or set GEMINI_API_KEY in your environment."
            )
        return genai.Client(api_key=key)

    def generate_embeddings(self, texts: List[str], model: str = DEFAULT_EMBEDDING_MODEL) -> List[List[float]]:
        """
        Generate vector embeddings for a list of texts using Gemini Embeddings API.
        """
        client = self.get_client()
        embeddings = []
        
        # Process in batches of 20 to avoid API payload size limits
        batch_size = 20
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            try:
                response = client.models.embed_content(
                    model=model,
                    contents=batch
                )
                
                # Check format of response.embeddings
                if hasattr(response, "embeddings") and response.embeddings:
                    for emb in response.embeddings:
                        if hasattr(emb, "values"):
                            embeddings.append(list(emb.values))
                        elif isinstance(emb, list):
                            embeddings.append(emb)
                        elif isinstance(emb, dict) and "values" in emb:
                            embeddings.append(emb["values"])
                elif hasattr(response, "embedding") and response.embedding:
                    embeddings.append(list(response.embedding.values))
            except Exception as e:
                # If embedding fails (e.g. rate limit), log and raise or fallback
                raise RuntimeError(f"Error generating embeddings with Gemini: {str(e)}")
                
        return embeddings

    def generate_summary(self, text: str, max_chars: int = 4000) -> str:
        """
        Generate a concise executive summary of a document.
        """
        try:
            client = self.get_client()
            sample_text = text[:max_chars]
            prompt = (
                "You are an expert AI document analyst. Provide a clear, concise 2-3 sentence "
                "summary of the following document content, highlighting its main subject, "
                "key entities or figures, and purpose:\n\n"
                f"{sample_text}"
            )
            response = client.models.generate_content(
                model=DEFAULT_MODEL,
                contents=prompt
            )
            return response.text.strip() if response.text else "Summary unavailable."
        except Exception:
            return "Document ingested successfully."

    def answer_query(
        self,
        query: str,
        retrieved_contexts: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]] = None,
        model: str = DEFAULT_MODEL
    ) -> str:
        """
        Answer user query using retrieved document context and chat history.
        """
        client = self.get_client()
        
        # Build context block
        context_parts = []
        for i, ctx in enumerate(retrieved_contexts, start=1):
            source_name = ctx.get("filename", "Unknown Document")
            section = ctx.get("metadata", {}).get("section") or ctx.get("metadata", {}).get("page") or ctx.get("metadata", {}).get("sheet") or f"Chunk {ctx.get('chunk_index', i)}"
            content = ctx.get("content", "").strip()
            context_parts.append(
                f"[Source {i}: {source_name} | Location: {section}]\n{content}"
            )
            
        context_str = "\n\n---\n\n".join(context_parts)
        
        # Build system instruction & prompt
        prompt = f"""You are a helpful, precise Personal AI Assistant. Your job is to answer the user's questions based on their uploaded personal documents and data (such as PDFs, Excel sheets, Word documents, text notes).

CONTEXT INFORMATION FROM USER'S DOCUMENTS:
=========================================
{context_str if context_str else "No matching document context found in the database."}
=========================================

USER QUESTION:
{query}

INSTRUCTIONS:
1. Carefully analyze the provided document context to formulate your response.
2. If the answer is found in the documents, provide a detailed, accurate, and well-structured answer. Cite the document name and section/page (e.g., "[Document.pdf, Page 2]").
3. If the document is a spreadsheet or table (Excel/CSV), interpret the figures, calculations, and row relationships carefully.
4. If the context does not contain enough information to answer the question completely:
   - State what information is available from the documents.
   - Clarify what is missing.
   - You may provide helpful general reasoning or guidance, clearly identifying it as general knowledge beyond the uploaded documents.
5. Format your output clearly using clean Markdown (headings, bullet points, tables where appropriate).
"""
        
        # Include recent history if provided
        history_msgs = []
        if chat_history:
            for msg in chat_history[-6:]:  # Keep last 3 turns
                role = "user" if msg.get("role") == "user" else "model"
                history_msgs.append(f"{role.upper()}: {msg.get('content', '')}")
                
        if history_msgs:
            prompt = "CONVERSATION HISTORY:\n" + "\n".join(history_msgs) + "\n\n" + prompt

        response = client.models.generate_content(
            model=model,
            contents=prompt
        )
        
        return response.text if response.text else "I was unable to generate an answer."

# Global singleton
ai_service = AIService()
