import csv
import json
from pathlib import Path
from typing import List, Dict, Any

def read_text_with_fallback(file_path: Path) -> str:
    """Try reading with UTF-8, then utf-8-sig, latin-1, cp1252."""
    encodings = ["utf-8", "utf-8-sig", "latin-1", "cp1252"]
    for enc in encodings:
        try:
            return file_path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return file_path.read_text(errors="ignore")

def parse_csv(file_path: Path) -> List[Dict[str, Any]]:
    """Parse CSV into tabular and row summaries."""
    text_content = read_text_with_fallback(file_path)
    lines = text_content.strip().splitlines()
    if not lines:
        return []
        
    reader = csv.reader(lines)
    rows = list(reader)
    if not rows:
        return []
        
    headers = rows[0]
    md_header = "| " + " | ".join(headers) + " |"
    md_sep = "| " + " | ".join(["---"] * len(headers)) + " |"
    
    table_lines = [f"=== CSV File: {file_path.name} (Total Rows: {len(rows)-1}) ===", md_header, md_sep]
    row_details = []
    
    for idx, row in enumerate(rows[1:], start=1):
        if not any(row):
            continue
        table_lines.append("| " + " | ".join(row) + " |")
        kv = [f"{headers[i]}: {row[i]}" for i in range(min(len(headers), len(row))) if row[i]]
        if kv:
            row_details.append(f"Row {idx}: " + ", ".join(kv))
            
    full_text = "\n".join(table_lines)
    if row_details:
        full_text += "\n\nRow Summary:\n" + "\n".join(row_details[:100])
        
    return [{
        "text": full_text,
        "section": "CSV Data",
        "metadata": {
            "type": "csv",
            "rows_count": len(rows) - 1,
            "columns": headers
        }
    }]

def parse_text(file_path: Path) -> List[Dict[str, Any]]:
    """Parse TXT, MD, JSON, log, and source code files."""
    ext = file_path.suffix.lower()
    if ext == ".csv":
        return parse_csv(file_path)
        
    content = read_text_with_fallback(file_path)
    if not content.strip():
        return []
        
    # If JSON, pretty print if valid
    if ext == ".json":
        try:
            parsed = json.loads(content)
            content = json.dumps(parsed, indent=2)
        except Exception:
            pass
            
    return [{
        "text": content.strip(),
        "section": "Full Document",
        "metadata": {
            "type": ext.lstrip(".") or "text"
        }
    }]
