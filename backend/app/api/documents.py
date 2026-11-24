from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pathlib import Path
import tempfile
import os

from app.database.sqlite_db import get_db
from app.database.models import Document
from app.rag.rag_pipeline import rag_pipeline

router = APIRouter(prefix="/api/documents", tags=["documents"])

@router.post("/upload")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db)):
    """Upload, validate, parse, chunk, and embed a document into SQLite & ChromaDB."""
    filename = file.filename or "uploaded_file"
    
    # Save to a temporary file first for validation
    with tempfile.NamedTemporaryFile(delete=False, suffix=Path(filename).suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = Path(tmp.name)

    try:
        doc = rag_pipeline.ingest_document(
            file_path=tmp_path,
            filename=filename,
            db=db
        )
        return {
            "status": "success",
            "message": f"Successfully ingested '{doc.filename}'",
            "document": {
                "id": doc.id,
                "filename": doc.filename,
                "file_type": doc.file_type,
                "file_size": doc.file_size,
                "upload_date": doc.upload_date.isoformat(),
                "processing_status": doc.processing_status,
                "error_message": doc.error_message
            }
        }
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except Exception:
                pass

@router.get("")
def list_documents(db: Session = Depends(get_db)):
    """Retrieve all uploaded documents and their processing status."""
    docs = db.query(Document).order_by(Document.upload_date.desc()).all()
    return {
        "documents": [
            {
                "id": d.id,
                "filename": d.filename,
                "file_type": d.file_type,
                "file_size": d.file_size,
                "upload_date": d.upload_date.isoformat(),
                "processing_status": d.processing_status,
                "total_chunks": len(d.chunks),
                "error_message": d.error_message
            }
            for d in docs
        ]
    }

@router.get("/{document_id}")
def get_document_details(document_id: str, db: Session = Depends(get_db)):
    """Get metadata and chunk details for a specific document."""
    doc = db.query(Document).filter(Document.id == document_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    return {
        "id": doc.id,
        "filename": doc.filename,
        "file_type": doc.file_type,
        "file_size": doc.file_size,
        "upload_date": doc.upload_date.isoformat(),
        "processing_status": doc.processing_status,
        "error_message": doc.error_message,
        "chunks": [
            {
                "id": c.id,
                "chunk_index": c.chunk_index,
                "page_number": c.page_number,
                "section_name": c.section_name,
                "snippet": c.content[:200] + "..."
            }
            for c in doc.chunks
        ]
    }

@router.delete("/{document_id}")
def delete_document(document_id: str, db: Session = Depends(get_db)):
    """Delete document from SQLite, ChromaDB, and disk."""
    success = rag_pipeline.delete_document(document_id, db)
    if not success:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {"status": "success", "message": "Document and all vector embeddings deleted."}

@router.post("/{document_id}/reprocess")
def reprocess_document(document_id: str, db: Session = Depends(get_db)):
    """Reprocess document: re-extract text and regenerate embeddings."""
    try:
        doc = rag_pipeline.reprocess_document(document_id, db)
        return {
            "status": "success",
            "message": f"Successfully reprocessed '{doc.filename}'",
            "document_id": doc.id,
            "total_chunks": len(doc.chunks)
        }
    except ValueError as ve:
        raise HTTPException(status_code=404, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reprocessing failed: {str(e)}")
