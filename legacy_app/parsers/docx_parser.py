import docx
from pathlib import Path
from typing import List, Dict, Any

def parse_docx(file_path: Path) -> List[Dict[str, Any]]:
    """
    Parse a Word document (.docx).
    Extracts paragraphs, headings, and tables preserving structure.
    """
    doc = docx.Document(str(file_path))
    sections = []
    current_section_title = "Document Start"
    current_text_blocks = []
    
    def flush_section():
        nonlocal current_text_blocks, current_section_title
        combined = "\n\n".join(b.strip() for b in current_text_blocks if b.strip())
        if combined:
            sections.append({
                "text": combined,
                "section": current_section_title,
                "metadata": {
                    "heading": current_section_title,
                    "type": "docx_section"
                }
            })
        current_text_blocks = []

    # Process paragraphs
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
            
        # Check if this paragraph is a Heading
        if p.style.name.startswith("Heading"):
            flush_section()
            current_section_title = text
            current_text_blocks.append(f"## {text}")
        else:
            current_text_blocks.append(text)
            
    # Process tables in document
    for t_idx, table in enumerate(doc.tables, start=1):
        table_rows = []
        for row in table.rows:
            row_cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            table_rows.append(row_cells)
            
        if table_rows:
            current_text_blocks.append(f"\n[Table {t_idx}]")
            headers = table_rows[0]
            current_text_blocks.append("| " + " | ".join(headers) + " |")
            current_text_blocks.append("| " + " | ".join(["---"] * len(headers)) + " |")
            for r in table_rows[1:]:
                current_text_blocks.append("| " + " | ".join(r) + " |")
                
    flush_section()
    
    # Fallback if empty sections
    if not sections:
        all_text = "\n\n".join([p.text.strip() for p in doc.paragraphs if p.text.strip()])
        if all_text:
            sections.append({
                "text": all_text,
                "section": "Main Body",
                "metadata": {"type": "docx_section"}
            })
            
    return sections
