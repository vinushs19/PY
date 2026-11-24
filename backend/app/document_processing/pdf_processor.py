import fitz  # PyMuPDF
from pathlib import Path
from typing import List, Dict, Any, Tuple

def extract_pdf_content(file_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Extract text and structure from a PDF file page by page.
    Detects scanned/image-only PDFs and flags warnings.
    Returns (pages_data, summary_metadata).
    """
    doc = fitz.open(str(file_path))
    total_pages = len(doc)
    pages_data = []
    has_text = False
    image_only_pages = 0

    for page_num in range(total_pages):
        page = doc[page_num]
        text = page.get_text("text").strip()
        
        # Check if page has images
        images = page.get_images()
        
        if not text and images:
            image_only_pages += 1
            text = f"[Scanned page {page_num + 1}: Image-only content detected. OCR is required to extract handwritten or raster text.]"

        if text:
            has_text = True
            pages_data.append({
                "text": text,
                "page_number": page_num + 1,
                "section_name": f"Page {page_num + 1}",
                "metadata": {
                    "page_number": page_num + 1,
                    "total_pages": total_pages,
                    "source_location": f"Page {page_num + 1}",
                    "has_images": bool(images)
                }
            })

    doc.close()

    summary_metadata = {
        "total_pages": total_pages,
        "scanned_pages_detected": image_only_pages,
        "is_scanned_pdf": (image_only_pages == total_pages and not has_text)
    }

    return pages_data, summary_metadata
