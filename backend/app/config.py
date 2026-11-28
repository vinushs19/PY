import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file (local dev only; Render uses dashboard env vars)
BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# ── Persistent data directory ───────────────────────────────────────────────
# On Render free tier the filesystem is ephemeral; on paid tiers you can mount
# a Render Disk at /data and set DATA_DIR=/data via an env var.
# Defaults to backend/data for local dev and Render free tier.
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
UPLOAD_DIR = DATA_DIR / "uploads"
CHROMA_PATH_DIR = Path(os.getenv("CHROMA_PATH", str(DATA_DIR / "chroma_db")))
DATABASE_PATH = DATA_DIR / "assistant.db"

# Ensure runtime directories exist on startup
DATA_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
CHROMA_PATH_DIR.mkdir(parents=True, exist_ok=True)

# ── Database ─────────────────────────────────────────────────────────────────
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATABASE_PATH.as_posix()}")

# ── Gemini AI ────────────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite").strip()
GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001").strip()

# ── Document processing ──────────────────────────────────────────────────────
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "20"))

# ── RAG tuning ───────────────────────────────────────────────────────────────
TOP_K_RETRIEVAL = int(os.getenv("TOP_K_RETRIEVAL", "5"))
RELEVANCE_THRESHOLD = float(os.getenv("RELEVANCE_THRESHOLD", "0.55"))

# ── Allowed upload extensions ─────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {
    ".pdf": "PDF Document",
    ".docx": "Word Document",
    ".doc": "Legacy Word Document",
    ".xlsx": "Excel Spreadsheet",
    ".xls": "Legacy Excel Spreadsheet",
    ".csv": "CSV Tabular File",
    ".pptx": "PowerPoint Presentation",
    ".txt": "Plain Text Document",
    ".md": "Markdown Document",
    ".json": "JSON Data File",
}

# Expose CHROMA_PATH as a string for vector_store.py
CHROMA_PATH = str(CHROMA_PATH_DIR)
