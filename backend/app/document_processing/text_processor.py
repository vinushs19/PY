import json
from pathlib import Path
from typing import List, Dict, Any, Tuple

def read_text_with_encoding(file_path: Path) -> str:
    """Read text trying utf-8, utf-8-sig, latin-1, cp1252."""
    for enc in ["utf-8", "utf-8-sig", "latin-1", "cp1252"]:
        try:
            return file_path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return file_path.read_text(errors="ignore")

def extract_text_content(file_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Extract plain text, markdown, or JSON files."""
    ext = file_path.suffix.lower()
    content = read_text_with_encoding(file_path).strip()
    
    if ext == ".json":
        try:
            parsed = json.loads(content)
            content = json.dumps(parsed, indent=2)
        except Exception:
            pass

    # Break into logical sections if markdown headers exist
    sections_data = []
    if ext == ".md" and "\n#" in content:
        lines = content.splitlines()
        current_header = "Intro"
        current_block = []

        for line in lines:
            if line.startswith("#"):
                if current_block:
                    sections_data.append({
                        "text": "\n".join(current_block).strip(),
                        "page_number": None,
                        "section_name": current_header,
                        "metadata": {
                            "section_name": current_header,
                            "source_location": f"Header: {current_header}"
                        }
                    })
                    current_block = []
                current_header = line.lstrip("#").strip()
            current_block.append(line)

        if current_block:
            sections_data.append({
                "text": "\n".join(current_block).strip(),
                "page_number": None,
                "section_name": current_header,
                "metadata": {
                    "section_name": current_header,
                    "source_location": f"Header: {current_header}"
                }
            })
    else:
        sections_data.append({
            "text": content,
            "page_number": None,
            "section_name": "Full Document",
            "metadata": {
                "section_name": "Full Document",
                "source_location": "Full Document"
            }
        })

    summary_metadata = {
        "character_count": len(content),
        "total_sections": len(sections_data)
    }

    return sections_data, summary_metadata
