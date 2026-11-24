from pathlib import Path
from typing import List, Dict, Any, Tuple

from app.document_processing.pdf_processor import extract_pdf_content
from app.document_processing.docx_processor import extract_docx_content
from app.document_processing.pptx_processor import extract_pptx_content
from app.document_processing.excel_processor import extract_excel_content
from app.document_processing.text_processor import extract_text_content
from app.document_processing.chunking import split_text_into_chunks

def process_file_into_chunks(
    file_path: Path,
    document_id: str,
    original_filename: str
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Dispatcher that extracts structured content based on file extension,
    splits sections into contextual chunks, and attaches comprehensive source metadata.
    """
    ext = file_path.suffix.lower()

    if ext == ".pdf":
        sections, summary_meta = extract_pdf_content(file_path)
    elif ext in [".docx", ".doc"]:
        sections, summary_meta = extract_docx_content(file_path)
    elif ext == ".pptx":
        sections, summary_meta = extract_pptx_content(file_path)
    elif ext in [".xlsx", ".xls", ".csv"]:
        sections, summary_meta = extract_excel_content(file_path)
    else:
        sections, summary_meta = extract_text_content(file_path)

    all_chunks = []
    chunk_counter = 0

    for sec in sections:
        sec_text = sec["text"]
        page_num = sec.get("page_number")
        section_name = sec.get("section_name")
        sec_meta = sec.get("metadata", {})

        base_meta = {
            "document_id": document_id,
            "filename": original_filename,
            "file_type": ext.lstrip("."),
            "page_number": page_num if page_num is not None else 0,
            "section_name": section_name or "Section",
            "source_location": sec_meta.get("source_location") or (f"Page {page_num}" if page_num else section_name or "Document")
        }

        # Apply boundary-aware chunking
        raw_chunks = split_text_into_chunks(
            text=sec_text,
            base_metadata=base_meta
        )

        for rc in raw_chunks:
            all_chunks.append({
                "chunk_id": rc["chunk_id"],
                "document_id": document_id,
                "chunk_index": chunk_counter,
                "content": rc["content"],
                "page_number": page_num,
                "section_name": section_name,
                "source_location": base_meta["source_location"],
                "metadata": rc["metadata"]
            })
            chunk_counter += 1

    summary_meta["total_chunks"] = len(all_chunks)
    return all_chunks, summary_meta
