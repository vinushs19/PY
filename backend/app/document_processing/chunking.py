import uuid
from typing import List, Dict, Any
from app.config import CHUNK_SIZE, CHUNK_OVERLAP

def split_text_into_chunks(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    chunk_overlap: int = CHUNK_OVERLAP,
    base_metadata: Dict[str, Any] = None
) -> List[Dict[str, Any]]:
    """
    Split text into overlapping chunks respecting natural paragraph, sentence, and word boundaries.
    Attaches source metadata (page, section, sheet, slide, document_id) to each chunk.
    """
    text = (text or "").strip()
    if not text:
        return []

    base_metadata = base_metadata or {}
    
    if len(text) <= chunk_size:
        return [{
            "chunk_id": str(uuid.uuid4()),
            "content": text,
            "chunk_index": 0,
            "metadata": base_metadata
        }]

    chunks = []
    start = 0
    text_len = len(text)
    chunk_idx = 0

    while start < text_len:
        end = min(start + chunk_size, text_len)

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

        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append({
                "chunk_id": str(uuid.uuid4()),
                "content": chunk_text,
                "chunk_index": chunk_idx,
                "metadata": base_metadata.copy()
            })
            chunk_idx += 1

        if end >= text_len:
            break

        start = max(start + 1, end - chunk_overlap)

    return chunks
