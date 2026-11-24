import uuid
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.config import UPLOAD_DIR
from app.database.models import Document, DocumentChunk
from app.document_processing import process_file_into_chunks
from app.utils.file_validation import compute_file_hash, sanitize_filename, validate_file
from app.ai.embedding_service import embedding_service
from app.rag.vector_store import vector_store

class RAGPipeline:
    def ingest_document(
        self,
        file_path: Path,
        filename: str,
        db: Session
    ) -> Document:
        """
        Full ingestion pipeline:
        1. Validate file & compute SHA256 hash.
        2. Check for duplicate file.
        3. Save file in UPLOAD_DIR.
        4. Create Document record in SQLite.
        5. Extract content and split into chunks.
        6. Generate embeddings using Gemini API.
        7. Store vectors in ChromaDB and chunks in SQLite.
        8. Mark status as completed.
        """
        clean_name = sanitize_filename(filename)
        content_bytes = file_path.read_bytes()
        file_size = len(content_bytes)

        # 1. Validation
        is_valid, err_msg = validate_file(clean_name, file_size, content_bytes)
        if not is_valid:
            raise ValueError(err_msg)

        # 2. Duplicate Detection
        file_hash = compute_file_hash(content_bytes)
        existing_doc = db.query(Document).filter(Document.file_hash == file_hash).first()
        if existing_doc:
            raise ValueError(f"Duplicate document detected: '{clean_name}' has the exact same content as existing document '{existing_doc.filename}' (ID: {existing_doc.id}).")

        # 3. Permanent storage path
        doc_id = str(uuid.uuid4())
        ext = file_path.suffix.lower()
        storage_filename = f"{doc_id}_{clean_name}"
        final_storage_path = UPLOAD_DIR / storage_filename
        final_storage_path.write_bytes(content_bytes)

        # 4. Create SQLite record
        doc_record = Document(
            id=doc_id,
            filename=clean_name,
            file_type=ext.lstrip("."),
            file_hash=file_hash,
            file_path=str(final_storage_path),
            file_size=file_size,
            processing_status="processing"
        )
        db.add(doc_record)
        db.commit()
        db.refresh(doc_record)

        try:
            # 5. Extract content and generate chunks
            chunks_data, summary_meta = process_file_into_chunks(final_storage_path, doc_id, clean_name)
            
            if not chunks_data:
                doc_record.processing_status = "completed"
                doc_record.error_message = "No readable text content extracted."
                db.commit()
                return doc_record

            # 6. Save chunks in SQLite
            sqlite_chunks = []
            chunk_texts = []
            chunk_ids = []
            chroma_metadatas = []

            for c in chunks_data:
                chunk_obj = DocumentChunk(
                    id=c["chunk_id"],
                    document_id=doc_id,
                    chunk_index=c["chunk_index"],
                    content=c["content"],
                    page_number=c.get("page_number"),
                    section_name=c.get("section_name"),
                    chunk_metadata=c.get("metadata", {})
                )
                sqlite_chunks.append(chunk_obj)
                chunk_texts.append(c["content"])
                chunk_ids.append(c["chunk_id"])
                
                # Metadata for ChromaDB
                chroma_meta = {
                    "document_id": doc_id,
                    "filename": clean_name,
                    "file_type": ext.lstrip("."),
                    "chunk_index": c["chunk_index"],
                    "source_location": c.get("source_location") or "Document"
                }
                if c.get("page_number") is not None:
                    chroma_meta["page_number"] = c["page_number"]
                if c.get("section_name"):
                    chroma_meta["section_name"] = str(c["section_name"])
                    
                chroma_metadatas.append(chroma_meta)

            db.bulk_save_objects(sqlite_chunks)
            db.commit()

            # 7. Generate vector embeddings & store in ChromaDB
            try:
                embeddings = embedding_service.get_batch_embeddings(chunk_texts)
                if embeddings and len(embeddings) == len(chunk_texts):
                    vector_store.add_chunks(
                        chunk_ids=chunk_ids,
                        documents=chunk_texts,
                        embeddings=embeddings,
                        metadatas=chroma_metadatas
                    )
            except Exception as emb_err:
                print(f"Warning: Vector embedding failed for doc {clean_name}: {emb_err}")
                doc_record.error_message = f"Embeddings partially failed: {str(emb_err)[:100]}"

            doc_record.processing_status = "completed"
            db.commit()
            db.refresh(doc_record)
            return doc_record

        except Exception as proc_err:
            db.rollback()
            doc_record.processing_status = "failed"
            doc_record.error_message = str(proc_err)
            db.commit()
            raise

    def delete_document(self, document_id: str, db: Session) -> bool:
        """Delete document from SQLite, ChromaDB, and disk."""
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return False

        # 1. Delete vectors from ChromaDB
        vector_store.delete_document_chunks(document_id)

        # 2. Delete file from storage
        try:
            p = Path(doc.file_path)
            if p.exists():
                p.unlink()
        except Exception as e:
            print(f"Warning: Failed to delete physical file {doc.file_path}: {e}")

        # 3. Delete from SQLite (cascades to chunks)
        db.delete(doc)
        db.commit()
        return True

    def reprocess_document(self, document_id: str, db: Session) -> Document:
        """Reprocess an existing document: clear old chunks and re-extract."""
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            raise ValueError(f"Document with ID {document_id} not found.")

        # 1. Remove old vectors from ChromaDB
        vector_store.delete_document_chunks(document_id)

        # 2. Remove old chunks from SQLite
        db.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()
        doc.processing_status = "processing"
        doc.error_message = None
        db.commit()

        # 3. Re-extract and re-embed
        file_path = Path(doc.file_path)
        if not file_path.exists():
            doc.processing_status = "failed"
            doc.error_message = "Original physical file not found on disk."
            db.commit()
            return doc

        chunks_data, summary_meta = process_file_into_chunks(file_path, doc.id, doc.filename)
        sqlite_chunks = []
        chunk_texts = []
        chunk_ids = []
        chroma_metadatas = []

        for c in chunks_data:
            chunk_obj = DocumentChunk(
                id=c["chunk_id"],
                document_id=doc.id,
                chunk_index=c["chunk_index"],
                content=c["content"],
                page_number=c.get("page_number"),
                section_name=c.get("section_name"),
                chunk_metadata=c.get("metadata", {})
            )
            sqlite_chunks.append(chunk_obj)
            chunk_texts.append(c["content"])
            chunk_ids.append(c["chunk_id"])
            chroma_metadatas.append({
                "document_id": doc.id,
                "filename": doc.filename,
                "file_type": doc.file_type,
                "chunk_index": c["chunk_index"],
                "source_location": c.get("source_location") or "Document"
            })

        db.bulk_save_objects(sqlite_chunks)
        db.commit()

        # Re-embed
        try:
            embeddings = embedding_service.get_batch_embeddings(chunk_texts)
            if embeddings and len(embeddings) == len(chunk_texts):
                vector_store.add_chunks(
                    chunk_ids=chunk_ids,
                    documents=chunk_texts,
                    embeddings=embeddings,
                    metadatas=chroma_metadatas
                )
        except Exception as emb_err:
            print(f"Warning: Vector embedding failed during reprocess: {emb_err}")
            doc.error_message = f"Embeddings partially failed: {str(emb_err)[:100]}"

        doc.processing_status = "completed"
        db.commit()
        db.refresh(doc)
        return doc

rag_pipeline = RAGPipeline()
