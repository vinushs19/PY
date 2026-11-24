from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database.sqlite_db import get_db, get_setting_value, set_setting_value
from app.database.models import Document, DocumentChunk
from app.rag.vector_store import vector_store
from app.ai.gemini_service import gemini_service
from app.config import (
    GEMINI_CHAT_MODEL,
    GEMINI_EMBEDDING_MODEL,
    CHUNK_SIZE,
    CHUNK_OVERLAP,
    TOP_K_RETRIEVAL,
    RELEVANCE_THRESHOLD,
    ALLOWED_EXTENSIONS
)

router = APIRouter(prefix="/api", tags=["system"])

class SettingUpdateRequest(BaseModel):
    api_key: Optional[str] = None
    chat_model: Optional[str] = None
    embedding_model: Optional[str] = None

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint reporting database, vector store, and document statistics."""
    doc_count = db.query(Document).count()
    chunk_count = db.query(DocumentChunk).count()
    chroma_count = vector_store.count()
    is_ai_ready = gemini_service.is_configured()

    return {
        "status": "healthy",
        "database": "connected",
        "total_documents": doc_count,
        "total_chunks": chunk_count,
        "vector_store_records": chroma_count,
        "ai_configured": is_ai_ready,
        "supported_formats": list(ALLOWED_EXTENSIONS.keys())
    }

@router.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    """Retrieve runtime settings and configuration status."""
    has_key = bool(gemini_service.get_api_key())
    return {
        "has_api_key": has_key,
        "chat_model": GEMINI_CHAT_MODEL,
        "embedding_model": GEMINI_EMBEDDING_MODEL,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "top_k": TOP_K_RETRIEVAL,
        "relevance_threshold": RELEVANCE_THRESHOLD
    }

@router.post("/settings")
def update_settings(req: SettingUpdateRequest, db: Session = Depends(get_db)):
    """Update application settings (e.g. Gemini API key)."""
    if req.api_key is not None:
        clean_key = req.api_key.strip()
        set_setting_value(db, "api_key", clean_key)
        gemini_service._cached_key = None
        gemini_service._client = None

    return {"status": "success", "message": "Settings updated successfully."}

@router.get("/models/status")
def get_model_status():
    """Verify Gemini AI model connectivity and responsiveness."""
    return gemini_service.test_connection()
