from pathlib import Path
from typing import List, Dict, Any, Tuple
import pptx

def extract_pptx_content(file_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Extract slides, slide numbers, titles, text shapes, and tables from a PowerPoint (.pptx) file.
    """
    prs = pptx.Presentation(str(file_path))
    slides_data = []

    for slide_idx, slide in enumerate(prs.slides, start=1):
        slide_text_blocks = []
        slide_title = f"Slide {slide_idx}"

        # Extract title if present
        if slide.shapes.title and slide.shapes.title.text.strip():
            slide_title = slide.shapes.title.text.strip()
            slide_text_blocks.append(f"## {slide_title}")

        # Iterate all shapes
        for shape in slide.shapes:
            if shape == slide.shapes.title:
                continue

            # Standard text shape
            if shape.has_text_frame:
                for paragraph in shape.text_frame.paragraphs:
                    line = paragraph.text.strip()
                    if line:
                        slide_text_blocks.append(line)

            # Table in slide
            elif shape.has_table:
                table = shape.table
                table_lines = ["[Slide Table]"]
                for row in table.rows:
                    row_vals = [c.text.strip().replace("\n", " ") for c in row.cells]
                    table_lines.append("| " + " | ".join(row_vals) + " |")
                slide_text_blocks.append("\n".join(table_lines))

        # Check speaker notes if any
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                slide_text_blocks.append(f"\n[Speaker Notes: {notes}]")

        combined = "\n\n".join(slide_text_blocks).strip()
        if combined:
            slides_data.append({
                "text": combined,
                "page_number": slide_idx,
                "section_name": slide_title,
                "metadata": {
                    "slide_number": slide_idx,
                    "section_name": slide_title,
                    "source_location": f"Slide {slide_idx}: {slide_title}"
                }
            })

    summary_metadata = {
        "total_slides": len(prs.slides),
        "slides_with_text": len(slides_data)
    }

    return slides_data, summary_metadata
