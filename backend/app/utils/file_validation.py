import hashlib
import re
from pathlib import Path
from typing import Tuple
from app.config import ALLOWED_EXTENSIONS, MAX_FILE_SIZE_MB

def compute_file_hash(content_bytes: bytes) -> str:
    """Calculate SHA256 hash of file content for duplicate detection."""
    sha = hashlib.sha256()
    sha.update(content_bytes)
    return sha.hexdigest()

def sanitize_filename(filename: str) -> str:
    """Strip dangerous path characters to prevent directory traversal attacks."""
    # Keep only basename
    clean_name = Path(filename).name
    # Replace non-alphanumeric (except standard delimiters) with underscore
    clean_name = re.sub(r'[^a-zA-Z0-9_\-\. ]', '_', clean_name)
    return clean_name.strip() or "unnamed_document"

def validate_file(filename: str, file_size: int, content_bytes: bytes) -> Tuple[bool, str]:
    """
    Validate extension, file size, and basic magic byte signatures.
    Returns (is_valid, error_message).
    """
    ext = Path(filename).suffix.lower()
    
    # 1. Extension check
    if ext not in ALLOWED_EXTENSIONS:
        return False, f"File format '{ext}' is not supported. Allowed formats: {', '.join(ALLOWED_EXTENSIONS.keys())}"

    # 2. Size check
    max_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    if file_size > max_bytes:
        return False, f"File size ({round(file_size/(1024*1024), 2)} MB) exceeds limit of {MAX_FILE_SIZE_MB} MB."

    if file_size == 0:
        return False, "Uploaded file is empty (0 bytes)."

    # 3. Magic byte signature check for common binary types
    if ext == ".pdf":
        if not content_bytes.startswith(b"%PDF-"):
            return False, "Invalid PDF file header."
    elif ext in [".docx", ".xlsx", ".pptx"]:
        # ZIP magic bytes PK\x03\x04
        if not (content_bytes.startswith(b"PK\x03\x04") or content_bytes.startswith(b"PK\x05\x06")):
            return False, f"Invalid {ext.upper()} archive signature."

    return True, ""
