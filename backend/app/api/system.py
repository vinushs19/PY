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
    api_key: Optional[str] = None          # Backwards-compatible alias for primary_api_key
    primary_api_key: Optional[str] = None
    fallback_api_key: Optional[str] = None
    active_key_slot: Optional[str] = None  # "primary" or "fallback"
    quota_limit: Optional[int] = None
    chat_model: Optional[str] = None
    embedding_model: Optional[str] = None

class TestKeyRequest(BaseModel):
    slot: Optional[str] = "primary"        # "primary" or "fallback"
    api_key: Optional[str] = None          # Optional explicit key to test before saving

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Health check endpoint reporting database, vector store, and document statistics."""
    doc_count = db.query(Document).count()
    chunk_count = db.query(DocumentChunk).count()
    chroma_count = vector_store.count()
    is_ai_ready = gemini_service.is_configured()
    token_stats = gemini_service.get_token_stats()

    return {
        "status": "healthy",
        "database": "connected",
        "total_documents": doc_count,
        "total_chunks": chunk_count,
        "vector_store_records": chroma_count,
        "ai_configured": is_ai_ready,
        "active_key_slot": token_stats["active_slot"],
        "supported_formats": list(ALLOWED_EXTENSIONS.keys())
    }

@router.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    """Retrieve runtime settings, token consumption statistics, and key slot status."""
    token_stats = gemini_service.get_token_stats()

    return {
        "has_api_key": token_stats["primary_configured"] or token_stats["fallback_configured"],
        "token_stats": token_stats,
        "chat_model": GEMINI_CHAT_MODEL,
        "embedding_model": GEMINI_EMBEDDING_MODEL,
        "chunk_size": CHUNK_SIZE,
        "chunk_overlap": CHUNK_OVERLAP,
        "top_k": TOP_K_RETRIEVAL,
        "relevance_threshold": RELEVANCE_THRESHOLD
    }

@router.post("/settings")
def update_settings(req: SettingUpdateRequest, db: Session = Depends(get_db)):
    """Update application settings, primary API key, fallback API key, or active slot."""
    # 1. Primary API key
    primary_key = req.primary_api_key if req.primary_api_key is not None else req.api_key
    if primary_key is not None:
        clean_primary = primary_key.strip()
        set_setting_value(db, "primary_api_key", clean_primary)
        set_setting_value(db, "api_key", clean_primary)  # keep alias in sync

    # 2. Fallback API key
    if req.fallback_api_key is not None:
        clean_fallback = req.fallback_api_key.strip()
        set_setting_value(db, "fallback_api_key", clean_fallback)

    # 3. Active key slot
    if req.active_key_slot is not None:
        slot = req.active_key_slot.strip().lower()
        if slot in ["primary", "fallback"]:
            set_setting_value(db, "active_key_slot", slot)

    # 4. Quota limit
    if req.quota_limit is not None and req.quota_limit > 0:
        set_setting_value(db, "token_quota_limit", str(req.quota_limit))

    # Reset cached client
    gemini_service._cached_key = None
    gemini_service._client = None

    return {
        "status": "success",
        "message": "Settings updated successfully.",
        "token_stats": gemini_service.get_token_stats()
    }

@router.post("/settings/reset-tokens")
def reset_tokens():
    """Reset token usage counter."""
    gemini_service.reset_token_stats()
    return {
        "status": "success",
        "message": "Token usage counter reset to 0.",
        "token_stats": gemini_service.get_token_stats()
    }

@router.post("/settings/test-key")
def test_key(req: TestKeyRequest):
    """Test connection of a specific key slot (primary or fallback)."""
    return gemini_service.test_connection(api_key_override=req.api_key, slot=req.slot)

@router.get("/models/status")
def get_model_status():
    """Verify Gemini AI model connectivity on the active key slot."""
    return gemini_service.test_connection()
