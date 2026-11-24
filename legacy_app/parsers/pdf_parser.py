import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Dict, Any

def parse_pdf(file_path: Path) -> List[Dict[str, Any]]:
    """
    Parse a PDF file, extracting text page by page with layout preservation.
    Returns list of dicts with text and metadata (page number, total pages).
    """
    sections = []
    doc = fitz.open(str(file_path))
    total_pages = len(doc)
    
    for page_num in range(total_pages):
        page = doc[page_num]
        text = page.get_text("text").strip()
        
        # If standard text is sparse, try blocks
        if not text:
            blocks = page.get_text("blocks")
            text = "\n".join(b[4].strip() for b in blocks if b[4].strip())
            
        if text:
            sections.append({
                "text": text,
                "section": f"Page {page_num + 1}",
                "metadata": {
                    "page": page_num + 1,
                    "total_pages": total_pages,
                    "type": "pdf_page"
                }
            })
            
    doc.close()
    return sections
