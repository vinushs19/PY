import uuid
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional

from app.config import DEFAULT_CHUNK_SIZE, DEFAULT_CHUNK_OVERLAP, TOP_K_RESULTS
from app.parsers import parse_file
from app.database import (
    insert_document,
    update_document_status,
    insert_chunk,
    get_all_chunks_with_embeddings,
    search_chunks_keyword,
    add_message,
    get_messages,
    create_conversation
)
from app.ai_service import ai_service

def chunk_text(text: str, chunk_size: int = DEFAULT_CHUNK_SIZE, overlap: int = DEFAULT_CHUNK_OVERLAP) -> List[str]:
    """
    Split text into overlapping chunks, attempting to break on paragraph or sentence boundaries.
    """
    text = text.strip()
    if not text:
        return []
    if len(text) <= chunk_size:
        return [text]
        
    chunks = []
    start = 0
    text_len = len(text)
    
    while start < text_len:
        end = min(start + chunk_size, text_len)
        
        # If not at the end of the text, try to find a natural boundary
        if end < text_len:
            # Look for double newline (paragraph break)
            para_break = text.rfind("\n\n", start + chunk_size // 2, end)
            if para_break != -1:
                end = para_break + 2
            else:
                # Look for sentence period
                period = text.rfind(". ", start + chunk_size // 2, end)
                if period != -1:
                    end = period + 2
                else:
                    # Look for single newline
                    nl = text.rfind("\n", start + chunk_size // 2, end)
                    if nl != -1:
                        end = nl + 1
                    else:
                        # Look for space
                        sp = text.rfind(" ", start + chunk_size // 2, end)
                        if sp != -1:
                            end = sp + 1
                            
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
            
        if end >= text_len:
            break
            
        start = max(start + 1, end - overlap)
        
    return chunks

def ingest_document(file_path: Path, original_filename: str) -> Dict[str, Any]:
    """
    Ingest a document: parse, chunk, embed, and store in SQLite database.
    """
    doc_id = str(uuid.uuid4())
    file_size = file_path.stat().st_size
    file_type = file_path.suffix.lower().lstrip(".")
    
    # 1. Register in database
    insert_document(doc_id, original_filename, file_type, file_size)
    
    try:
        # 2. Parse file
        sections = parse_file(file_path)
        if not sections:
            update_document_status(doc_id, "empty", 0, "No readable text found in document.")
            return {"document_id": doc_id, "status": "empty", "chunks": 0}
            
        # 3. Create chunks
        all_chunks_data = []
        for sec in sections:
            sec_text = sec["text"]
            sec_name = sec.get("section", "Section")
            sec_meta = sec.get("metadata", {})
            sec_meta["section"] = sec_name
            sec_meta["filename"] = original_filename
            
            sub_chunks = chunk_text(sec_text)
            for ch in sub_chunks:
                all_chunks_data.append({
                    "content": ch,
                    "metadata": sec_meta
                })
                
        total_chunks = len(all_chunks_data)
        if total_chunks == 0:
            update_document_status(doc_id, "empty", 0, "No chunks generated.")
            return {"document_id": doc_id, "status": "empty", "chunks": 0}

        # 4. Generate summary
        combined_text_sample = "\n\n".join(ch["content"] for ch in all_chunks_data[:5])
        summary = ""
        try:
            summary = ai_service.generate_summary(combined_text_sample)
        except Exception:
            summary = f"{file_type.upper()} document containing {total_chunks} sections."

        # 5. Generate embeddings if API key is configured
        chunk_texts = [c["content"] for c in all_chunks_data]
        embeddings = []
        try:
            embeddings = ai_service.generate_embeddings(chunk_texts)
        except Exception as e:
            # Fallback to no embeddings; FTS keyword search will still work
            print(f"Warning: Could not generate vector embeddings: {e}. Storing text for keyword search.")
            embeddings = [None] * total_chunks

        # 6. Store each chunk in SQLite
        for idx, ch in enumerate(all_chunks_data):
            chunk_id = str(uuid.uuid4())
            emb = embeddings[idx] if idx < len(embeddings) else None
            insert_chunk(
                chunk_id=chunk_id,
                doc_id=doc_id,
                chunk_index=idx,
                content=ch["content"],
                metadata=ch["metadata"],
                embedding=emb
            )

        # 7. Update document status
        update_document_status(doc_id, "ready", total_chunks, summary)
        
        return {
            "document_id": doc_id,
            "filename": original_filename,
            "status": "ready",
            "total_chunks": total_chunks,
            "summary": summary
        }

    except Exception as e:
        update_document_status(doc_id, f"error: {str(e)[:100]}", 0, str(e))
        raise

def cosine_similarity_matrix(query_vec: np.ndarray, doc_vectors: np.ndarray) -> np.ndarray:
    """Compute cosine similarity between 1D query vector and 2D matrix of document vectors."""
    dot_products = np.dot(doc_vectors, query_vec)
    q_norm = np.linalg.norm(query_vec)
    doc_norms = np.linalg.norm(doc_vectors, axis=1)
    
    # Avoid division by zero
    denominator = (doc_norms * q_norm)
    denominator[denominator == 0] = 1e-10
    return dot_products / denominator

def retrieve_relevant_chunks(query: str, top_k: int = TOP_K_RESULTS) -> List[Dict[str, Any]]:
    """
    Hybrid retrieval combining vector semantic similarity and SQLite FTS5 keyword matching.
    """
    # 1. Vector Search
    vector_results = []
    try:
        query_embeddings = ai_service.generate_embeddings([query])
        if query_embeddings and query_embeddings[0]:
            q_vec = np.array(query_embeddings[0], dtype=np.float32)
            all_chunks = get_all_chunks_with_embeddings()
            
            if all_chunks:
                doc_vectors = np.array([c["embedding"] for c in all_chunks], dtype=np.float32)
                sims = cosine_similarity_matrix(q_vec, doc_vectors)
                
                # Pair with chunks
                for i, score in enumerate(sims):
                    all_chunks[i]["score"] = float(score)
                    all_chunks[i]["retrieval_type"] = "vector"
                    
                all_chunks.sort(key=lambda x: x["score"], reverse=True)
                vector_results = all_chunks[:top_k * 2]
    except Exception as e:
        print(f"Vector search skipped or failed: {e}")

    # 2. Keyword Search (FTS5)
    keyword_results = search_chunks_keyword(query, limit=top_k * 2)

    # 3. Reciprocal Rank Fusion (RRF) to merge and rerank
    k_rrf = 60
    rrf_scores = {}
    chunk_store = {}

    for rank, item in enumerate(vector_results):
        cid = item["id"]
        chunk_store[cid] = item
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (k_rrf + rank + 1))

    for rank, item in enumerate(keyword_results):
        cid = item["id"]
        if cid not in chunk_store:
            chunk_store[cid] = item
        rrf_scores[cid] = rrf_scores.get(cid, 0.0) + (1.0 / (k_rrf + rank + 1))

    # Sort merged chunks by combined RRF score
    sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
    top_chunks = []
    for cid in sorted_ids[:top_k]:
        item = chunk_store[cid]
        # Clean embedding from output dict to save memory/bandwidth
        item.pop("embedding", None)
        item["rrf_score"] = rrf_scores[cid]
        top_chunks.append(item)

    return top_chunks

def answer_user_query(query: str, conversation_id: Optional[str] = None) -> Dict[str, Any]:
    """
    End-to-end RAG workflow:
    1. Retrieve relevant contexts
    2. Fetch conversation history
    3. Generate AI response
    4. Store message and sources in SQLite
    """
    if not conversation_id:
        conversation_id = str(uuid.uuid4())
        create_conversation(conversation_id, title=query[:40] + ("..." if len(query) > 40 else ""))

    # 1. Retrieve context
    contexts = retrieve_relevant_chunks(query, top_k=TOP_K_RESULTS)

    # 2. Get past messages for multi-turn conversation
    past_messages = get_messages(conversation_id)
    history = [{"role": m["role"], "content": m["content"]} for m in past_messages]

    # 3. Ask AI service to analyze and respond
    answer = ai_service.answer_query(
        query=query,
        retrieved_contexts=contexts,
        chat_history=history
    )

    # 4. Prepare sources for transparency and citation
    sources = []
    for ctx in contexts:
        sources.append({
            "chunk_id": ctx.get("id"),
            "document_id": ctx.get("document_id"),
            "filename": ctx.get("filename"),
            "section": ctx.get("metadata", {}).get("section", "Section"),
            "snippet": ctx.get("content", "")[:250] + "...",
            "score": round(ctx.get("score", ctx.get("rrf_score", 0.0)), 4)
        })

    # 5. Save to database
    user_msg_id = str(uuid.uuid4())
    ai_msg_id = str(uuid.uuid4())
    add_message(user_msg_id, conversation_id, "user", query, sources=[])
    add_message(ai_msg_id, conversation_id, "assistant", answer, sources=sources)

    return {
        "conversation_id": conversation_id,
        "query": query,
        "answer": answer,
        "sources": sources
    }
