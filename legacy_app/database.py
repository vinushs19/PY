import sqlite3
import json
import numpy as np
from datetime import datetime
from typing import List, Dict, Any, Optional
from app.config import DB_PATH

def get_db_connection() -> sqlite3.Connection:
    """Return a configured SQLite database connection with row factory enabled."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initialize the database tables and full-text search indexes."""
    with get_db_connection() as conn:
        cursor = conn.cursor()
        
        # Settings table (stores API key, model configurations, etc.)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );
        """)
        
        # Documents registry
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                filename TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER NOT NULL,
                upload_time TEXT NOT NULL,
                total_chunks INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                summary TEXT DEFAULT ''
            );
        """)
        
        # Document text chunks with vector embedding storage
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS document_chunks (
                id TEXT PRIMARY KEY,
                document_id TEXT NOT NULL,
                chunk_index INTEGER NOT NULL,
                content TEXT NOT NULL,
                metadata_json TEXT DEFAULT '{}',
                embedding BLOB,
                FOREIGN KEY (document_id) REFERENCES documents (id) ON DELETE CASCADE
            );
        """)
        
        # Full-Text Search 5 virtual table for keyword retrieval
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                chunk_id UNINDEXED,
                document_id UNINDEXED,
                content
            );
        """)
        
        # Conversations table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
        """)
        
        # Chat messages history
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id TEXT PRIMARY KEY,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                sources_json TEXT DEFAULT '[]',
                created_at TEXT NOT NULL,
                FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
            );
        """)
        
        conn.commit()

# --- Setting Helpers ---

def get_setting(key: str, default: Optional[str] = None) -> Optional[str]:
    with get_db_connection() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

def set_setting(key: str, value: str):
    with get_db_connection() as conn:
        conn.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
        conn.commit()

# --- Document & Chunk Helpers ---

def insert_document(doc_id: str, filename: str, file_type: str, file_size: int, summary: str = ""):
    with get_db_connection() as conn:
        conn.execute("""
            INSERT INTO documents (id, filename, file_type, file_size, upload_time, total_chunks, status, summary)
            VALUES (?, ?, ?, ?, ?, 0, 'indexing', ?)
        """, (doc_id, filename, file_type, file_size, datetime.now().isoformat(), summary))
        conn.commit()

def update_document_status(doc_id: str, status: str, total_chunks: int = 0, summary: str = ""):
    with get_db_connection() as conn:
        if summary:
            conn.execute("""
                UPDATE documents 
                SET status = ?, total_chunks = ?, summary = ?
                WHERE id = ?
            """, (status, total_chunks, summary, doc_id))
        else:
            conn.execute("""
                UPDATE documents 
                SET status = ?, total_chunks = ?
                WHERE id = ?
            """, (status, total_chunks, doc_id))
        conn.commit()

def insert_chunk(chunk_id: str, doc_id: str, chunk_index: int, content: str, metadata: dict, embedding: Optional[List[float]] = None):
    with get_db_connection() as conn:
        emb_blob = np.array(embedding, dtype=np.float32).tobytes() if embedding else None
        meta_str = json.dumps(metadata)
        
        conn.execute("""
            INSERT INTO document_chunks (id, document_id, chunk_index, content, metadata_json, embedding)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (chunk_id, doc_id, chunk_index, content, meta_str, emb_blob))
        
        # Also index into FTS5 for fast keyword search
        conn.execute("""
            INSERT INTO chunks_fts (chunk_id, document_id, content)
            VALUES (?, ?, ?)
        """, (chunk_id, doc_id, content))
        
        conn.commit()

def get_all_documents() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        rows = conn.execute("SELECT * FROM documents ORDER BY upload_time DESC").fetchall()
        return [dict(row) for row in rows]

def get_document(doc_id: str) -> Optional[Dict[str, Any]]:
    with get_db_connection() as conn:
        row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
        return dict(row) if row else None

def delete_document(doc_id: str):
    with get_db_connection() as conn:
        conn.execute("DELETE FROM chunks_fts WHERE document_id = ?", (doc_id,))
        conn.execute("DELETE FROM document_chunks WHERE document_id = ?", (doc_id,))
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        conn.commit()

def get_all_chunks_with_embeddings() -> List[Dict[str, Any]]:
    """Retrieve all chunks with their embeddings for vector similarity search."""
    with get_db_connection() as conn:
        query = """
            SELECT dc.id, dc.document_id, dc.chunk_index, dc.content, dc.metadata_json, dc.embedding,
                   d.filename, d.file_type
            FROM document_chunks dc
            JOIN documents d ON dc.document_id = d.id
            WHERE dc.embedding IS NOT NULL
        """
        rows = conn.execute(query).fetchall()
        results = []
        for row in rows:
            emb = None
            if row["embedding"]:
                emb = np.frombuffer(row["embedding"], dtype=np.float32)
            results.append({
                "id": row["id"],
                "document_id": row["document_id"],
                "chunk_index": row["chunk_index"],
                "content": row["content"],
                "metadata": json.loads(row["metadata_json"]),
                "embedding": emb,
                "filename": row["filename"],
                "file_type": row["file_type"]
            })
        return results

def search_chunks_keyword(query: str, limit: int = 5) -> List[Dict[str, Any]]:
    """Full-text search using SQLite FTS5."""
    with get_db_connection() as conn:
        # Sanitize query for FTS5
        cleaned = "".join(c if c.isalnum() or c.isspace() else " " for c in query).strip()
        if not cleaned:
            return []
        
        fts_query = " OR ".join(f'"{word}"' for word in cleaned.split() if len(word) > 2)
        if not fts_query:
            return []
            
        sql = """
            SELECT dc.id, dc.document_id, dc.chunk_index, dc.content, dc.metadata_json,
                   d.filename, d.file_type, bm25(chunks_fts) as rank
            FROM chunks_fts fts
            JOIN document_chunks dc ON fts.chunk_id = dc.id
            JOIN documents d ON dc.document_id = d.id
            WHERE chunks_fts MATCH ?
            ORDER BY rank
            LIMIT ?
        """
        try:
            rows = conn.execute(sql, (fts_query, limit)).fetchall()
            return [{
                "id": row["id"],
                "document_id": row["document_id"],
                "chunk_index": row["chunk_index"],
                "content": row["content"],
                "metadata": json.loads(row["metadata_json"]),
                "filename": row["filename"],
                "file_type": row["file_type"],
                "fts_score": float(row["rank"])
            } for row in rows]
        except Exception:
            return []

# --- Conversation & Message Helpers ---

def create_conversation(conv_id: str, title: str = "New Chat") -> Dict[str, Any]:
    now = datetime.now().isoformat()
    with get_db_connection() as conn:
        conn.execute("""
            INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
        """, (conv_id, title, now, now))
        conn.commit()
    return {"id": conv_id, "title": title, "created_at": now, "updated_at": now}

def get_conversations() -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        rows = conn.execute("SELECT * FROM conversations ORDER BY updated_at DESC").fetchall()
        return [dict(row) for row in rows]

def get_messages(conv_id: str) -> List[Dict[str, Any]]:
    with get_db_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC
        """, (conv_id,)).fetchall()
        results = []
        for r in rows:
            item = dict(r)
            item["sources"] = json.loads(item.get("sources_json", "[]"))
            results.append(item)
        return results

def add_message(msg_id: str, conv_id: str, role: str, content: str, sources: Optional[List[dict]] = None):
    now = datetime.now().isoformat()
    sources_str = json.dumps(sources or [])
    with get_db_connection() as conn:
        conn.execute("""
            INSERT INTO messages (id, conversation_id, role, content, sources_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (msg_id, conv_id, role, content, sources_str, now))
        conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conv_id))
        conn.commit()

def delete_conversation(conv_id: str):
    with get_db_connection() as conn:
        conn.execute("DELETE FROM messages WHERE conversation_id = ?", (conv_id,))
        conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        conn.commit()
