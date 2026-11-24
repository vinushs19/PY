import docx
from pathlib import Path
from typing import List, Dict, Any, Tuple

def extract_docx_content(file_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Extract headings, paragraphs, and embedded tables from a Word (.docx) document.
    """
    doc = docx.Document(str(file_path))
    sections_data = []
    current_heading = "Document Beginning"
    current_lines = []

    def flush_section():
        nonlocal current_lines, current_heading
        combined = "\n\n".join(l.strip() for l in current_lines if l.strip())
        if combined:
            sections_data.append({
                "text": combined,
                "page_number": None,
                "section_name": current_heading,
                "metadata": {
                    "section_name": current_heading,
                    "source_location": f"Section: {current_heading}"
                }
            })
        current_lines = []

    for p in doc.paragraphs:
        txt = p.text.strip()
        if not txt:
            continue
        if p.style.name.startswith("Heading"):
            flush_section()
            current_heading = txt
            current_lines.append(f"### {txt}")
        else:
            current_lines.append(txt)

    # Process embedded tables
    for idx, table in enumerate(doc.tables, start=1):
        table_rows = []
        for row in table.rows:
            table_rows.append([cell.text.strip().replace("\n", " ") for cell in row.cells])
            
        if table_rows:
            current_lines.append(f"\n[Table {idx}]")
            headers = table_rows[0]
            current_lines.append("| " + " | ".join(headers) + " |")
            current_lines.append("| " + " | ".join(["---"] * len(headers)) + " |")
            for r in table_rows[1:]:
                current_lines.append("| " + " | ".join(r) + " |")

    flush_section()

    summary_metadata = {
        "total_paragraphs": len(doc.paragraphs),
        "total_tables": len(doc.tables),
        "total_sections": len(sections_data)
    }

    return sections_data, summary_metadata
