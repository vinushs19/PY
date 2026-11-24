import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.database.models import Conversation, Message, Source

class ConversationService:
    def create_conversation(self, db: Session, title: str = "New Conversation") -> Conversation:
        conv = Conversation(
            id=str(uuid.uuid4()),
            title=title[:100]
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    def get_all_conversations(self, db: Session) -> List[Conversation]:
        return db.query(Conversation).order_by(Conversation.updated_at.desc()).all()

    def get_conversation(self, db: Session, conversation_id: str) -> Optional[Conversation]:
        return db.query(Conversation).filter(Conversation.id == conversation_id).first()

    def get_conversation_messages(self, db: Session, conversation_id: str) -> List[Dict[str, Any]]:
        messages = db.query(Message).filter(Message.conversation_id == conversation_id).order_by(Message.timestamp.asc()).all()
        formatted = []
        for m in messages:
            sources_list = []
            for s in m.sources:
                sources_list.append({
                    "id": s.id,
                    "document_id": s.document_id,
                    "filename": s.document.filename if s.document else "Spreadsheet Calculation",
                    "source_location": s.source_location,
                    "relevance_score": s.relevance_score,
                    "snippet": s.snippet
                })
            formatted.append({
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "timestamp": m.timestamp.isoformat(),
                "knowledge_source": m.knowledge_source,
                "sources": sources_list
            })
        return formatted

    def add_message(
        self,
        db: Session,
        conversation_id: str,
        role: str,
        content: str,
        knowledge_source: str = "general",
        sources: Optional[List[Dict[str, Any]]] = None
    ) -> Message:
        msg = Message(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            role=role,
            content=content,
            knowledge_source=knowledge_source
        )
        db.add(msg)
        
        # Add sources if any
        if sources:
            for s in sources:
                src_record = Source(
                    id=str(uuid.uuid4()),
                    message_id=msg.id,
                    document_id=s.get("document_id"),
                    chunk_id=s.get("chunk_id"),
                    source_location=s.get("source_location") or "Document",
                    relevance_score=float(s.get("relevance_score", 0.0)),
                    snippet=s.get("snippet")
                )
                db.add(src_record)

        # Update conversation updated_at and title if first message
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if conv:
            conv.updated_at = datetime.utcnow()
            if conv.title == "New Conversation" and role == "user":
                clean_title = content.strip().replace("\n", " ")
                conv.title = clean_title[:45] + ("..." if len(clean_title) > 45 else "")

        db.commit()
        db.refresh(msg)
        return msg

    def delete_conversation(self, db: Session, conversation_id: str) -> bool:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
        if not conv:
            return False
        db.delete(conv)
        db.commit()
        return True

conversation_service = ConversationService()
