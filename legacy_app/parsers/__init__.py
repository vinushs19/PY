from pathlib import Path
from typing import List, Dict, Any
from app.parsers.pdf_parser import parse_pdf
from app.parsers.excel_parser import parse_excel
from app.parsers.docx_parser import parse_docx
from app.parsers.text_parser import parse_text

SUPPORTED_EXTENSIONS = {
    ".pdf": "PDF Document",
    ".docx": "Word Document",
    ".xlsx": "Excel Spreadsheet",
    ".xlsm": "Excel Spreadsheet (Macro)",
    ".csv": "CSV Spreadsheet",
    ".txt": "Plain Text",
    ".md": "Markdown Document",
    ".json": "JSON Data",
    ".log": "Log File",
    ".py": "Python Script",
    ".html": "HTML Document"
}

def is_supported(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS

def parse_file(file_path: Path) -> List[Dict[str, Any]]:
    """
    Parse any supported document and return standard structured sections:
    [
        {
            "text": "...",
            "section": "Page 1" / "Sheet 1" / "Section Name",
            "metadata": {...}
        },
        ...
    ]
    """
    ext = file_path.suffix.lower()
    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext in [".xlsx", ".xlsm"]:
        return parse_excel(file_path)
    elif ext == ".docx":
        return parse_docx(file_path)
    elif ext in [".txt", ".md", ".csv", ".json", ".log", ".py", ".html"]:
        return parse_text(file_path)
    else:
        # Fallback to text reader
        return parse_text(file_path)
