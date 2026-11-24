import os
import shutil
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from pydantic import BaseModel

from app.config import UPLOAD_DIR
from app.database import (
    get_all_documents,
    get_document,
    delete_document,
    get_conversations,
    get_messages,
    delete_conversation,
    get_setting,
    set_setting,
    get_db_connection
)
from app.parsers import is_supported, SUPPORTED_EXTENSIONS
from app.rag_engine import ingest_document, answer_user_query
from app.ai_service import ai_service

router = APIRouter(prefix="/api")

# --- Pydantic Request Models ---
class ChatRequest(BaseModel):
    query: str
    conversation_id: Optional[str] = None

class ApiKeyRequest(BaseModel):
    api_key: str

# --- Endpoints ---

@router.get("/status")
def get_system_status():
    """Get system health, active API key status, and document statistics."""
    has_api_key = bool(ai_service.get_api_key())
    docs = get_all_documents()
    total_chunks = sum(d.get("total_chunks", 0) for d in docs)
    
    return {
        "status": "online",
        "has_api_key": has_api_key,
        "total_documents": len(docs),
        "total_chunks": total_chunks,
        "supported_formats": list(SUPPORTED_EXTENSIONS.keys())
    }

@router.post("/settings/api-key")
def update_api_key(req: ApiKeyRequest):
    """Save Gemini API key to SQLite settings."""
    clean_key = req.api_key.strip()
    if not clean_key:
        raise HTTPException(status_code=400, detail="API key cannot be empty.")
    set_setting("api_key", clean_key)
    ai_service._api_key = clean_key
    return {"status": "success", "message": "API key successfully saved."}

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and ingest a document into the database."""
    filename = file.filename or "uploaded_file"
    file_path = UPLOAD_DIR / filename
    
    # Save file to disk
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    ext = file_path.suffix.lower()
    if not is_supported(file_path):
        # Clean up unsupported file
        try:
            file_path.unlink()
        except Exception:
            pass
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Supported: {', '.join(SUPPORTED_EXTENSIONS.keys())}"
        )
        
    try:
        result = ingest_document(file_path, filename)
        return {
            "status": "success",
            "message": f"Successfully ingested '{filename}' with {result.get('total_chunks', 0)} chunks.",
            "document": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

@router.get("/documents")
def list_documents():
    """List all ingested documents in the SQLite database."""
    return {"documents": get_all_documents()}

@router.delete("/documents/{doc_id}")
def remove_document(doc_id: str):
    """Delete a document and its chunks from the database."""
    doc = get_document(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    delete_document(doc_id)
    return {"status": "success", "message": f"Document '{doc['filename']}' deleted."}

@router.post("/chat")
def chat(req: ChatRequest):
    """Receive user query, retrieve relevant contexts, analyze with AI, and return response."""
    query_text = req.query.strip()
    if not query_text:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
        
    if not ai_service.get_api_key():
        raise HTTPException(
            status_code=400,
            detail="API Key is not configured. Please enter your Gemini API key in the settings panel."
        )
        
    try:
        response = answer_user_query(query_text, conversation_id=req.conversation_id)
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")

@router.get("/conversations")
def list_conversations():
    """Get list of past conversations."""
    return {"conversations": get_conversations()}

@router.get("/conversations/{conv_id}/messages")
def get_conversation_history(conv_id: str):
    """Get message history for a specific conversation."""
    messages = get_messages(conv_id)
    return {"conversation_id": conv_id, "messages": messages}

@router.delete("/conversations/{conv_id}")
def remove_conversation(conv_id: str):
    """Delete a conversation history."""
    delete_conversation(conv_id)
    return {"status": "success"}

@router.post("/reset-database")
def reset_database():
    """Clear all documents, chunks, and chat history while preserving settings."""
    with get_db_connection() as conn:
        conn.execute("DELETE FROM messages;")
        conn.execute("DELETE FROM conversations;")
        conn.execute("DELETE FROM chunks_fts;")
        conn.execute("DELETE FROM document_chunks;")
        conn.execute("DELETE FROM documents;")
        conn.commit()
    return {"status": "success", "message": "Database successfully reset."}
