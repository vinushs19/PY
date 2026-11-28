import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.database.sqlite_db import init_db
from app.api.documents import router as documents_router
from app.api.chat import router as chat_router
from app.api.history import router as history_router
from app.api.system import router as system_router

# Path to built React frontend
# Works both locally (root/frontend/dist) and on Render (root/frontend/dist)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize SQLite database models on startup
    init_db()
    print(f"✅ Database initialized")
    print(f"✅ Frontend dist: {FRONTEND_DIST} (exists={FRONTEND_DIST.exists()})")
    yield

app = FastAPI(
    title="Personal AI Assistant API",
    description="Hybrid RAG-Based Document Intelligence Chatbot API powered by Google Gemini & ChromaDB",
    version="2.0.0",
    lifespan=lifespan
)

# CORS — allow all origins (safe since API key is server-side only)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(documents_router)
app.include_router(chat_router)
app.include_router(history_router)
app.include_router(system_router)

# Mount React static assets if built
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}")
    async def serve_react_app(full_path: str):
        # Don't intercept API or docs routes
        if full_path.startswith("api/") or full_path == "api" or full_path.startswith("docs") or full_path.startswith("openapi.json"):
            raise HTTPException(status_code=404, detail="Endpoint not found")
        file_path = FRONTEND_DIST / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
else:
    @app.get("/")
    def root():
        return {
            "name": "Personal AI Assistant Backend",
            "status": "online",
            "docs_url": "/docs",
            "frontend_status": "Run 'npm run build' in frontend/ to serve bundled React UI, or 'npm run dev' on port 5173"
        }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
