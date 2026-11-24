from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from app.database.sqlite_db import get_db
from app.database.models import Document
from app.rag.retriever import retriever
from app.services.spreadsheet_service import spreadsheet_service
from app.services.conversation_service import conversation_service
from app.ai.query_router import query_router, QueryIntent
from app.ai.response_generator import response_generator

router = APIRouter(prefix="/api/chat", tags=["chat"])

class ChatRequest(BaseModel):
    query: str = Field(..., description="The user's question or message")
    conversation_id: Optional[str] = Field(None, description="Active conversation ID or null for new chat")
    document_id: Optional[str] = Field(None, description="Optional document filter")

@router.post("")
def chat_endpoint(req: ChatRequest, db: Session = Depends(get_db)):
    """
    Main Chat & RAG endpoint implementing Hybrid AI Knowledge Routing:
    - Personal Document Knowledge
    - General Gemini AI Knowledge
    - Combined Knowledge (Personal facts + Real-world illustration)
    - Deterministic Spreadsheet Analysis (Safe Pandas)
    """
    clean_query = req.query.strip()
    if not clean_query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    # 1. Ensure conversation exists
    conv_id = req.conversation_id
    if not conv_id:
        conv = conversation_service.create_conversation(db, title=clean_query[:45])
        conv_id = conv.id
    else:
        conv = conversation_service.get_conversation(db, conv_id)
        if not conv:
            conv = conversation_service.create_conversation(db, title=clean_query[:45])
            conv_id = conv.id

    # 2. Check document registry
    doc_count = db.query(Document).filter(Document.processing_status == "completed").count()
    has_docs = doc_count > 0
    spreadsheet_docs = spreadsheet_service.get_spreadsheet_documents(db)
    has_spreadsheets = len(spreadsheet_docs) > 0

    # 3. Retrieve relevant chunks from ChromaDB
    retrieved_chunks = []
    if has_docs:
        retrieved_chunks = retriever.retrieve(
            query=clean_query,
            document_id=req.document_id,
            enforce_threshold=True
        )

    # 4. Check for Spreadsheet Analysis if spreadsheets exist
    spreadsheet_insights = None
    if has_spreadsheets:
        spreadsheet_insights = spreadsheet_service.safe_analyze(clean_query, db)

    # 5. Route Query Intent
    past_messages = conversation_service.get_conversation_messages(db, conv_id)
    intent = query_router.route_query(
        query=clean_query,
        has_documents=has_docs,
        has_spreadsheets=has_spreadsheets,
        retrieved_chunks=retrieved_chunks,
        has_conversation_history=len(past_messages) > 0
    )

    # If routed as spreadsheet but no calculations matched, fallback to document or general
    if intent == QueryIntent.SPREADSHEET and (not spreadsheet_insights or not spreadsheet_insights.get("computed_insights")):
        intent = QueryIntent.DOCUMENT if retrieved_chunks else QueryIntent.GENERAL

    # 6. Generate Response
    try:
        gen_result = response_generator.generate_response(
            query=clean_query,
            intent=intent,
            retrieved_chunks=retrieved_chunks,
            spreadsheet_insights=spreadsheet_insights,
            chat_history=[{"role": m["role"], "content": m["content"]} for m in past_messages]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Generation Failed: {str(e)}")

    # 7. Persist messages in SQLite
    conversation_service.add_message(
        db=db,
        conversation_id=conv_id,
        role="user",
        content=clean_query
    )

    assistant_msg = conversation_service.add_message(
        db=db,
        conversation_id=conv_id,
        role="assistant",
        content=gen_result["answer"],
        knowledge_source=gen_result["knowledge_source"],
        sources=gen_result.get("sources", [])
    )

    return {
        "conversation_id": conv_id,
        "message_id": assistant_msg.id,
        "query": clean_query,
        "answer": gen_result["answer"],
        "knowledge_source": gen_result["knowledge_source"],
        "sources": gen_result.get("sources", []),
        "timestamp": assistant_msg.timestamp.isoformat()
    }
