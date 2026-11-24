# Personal AI Assistant – Hybrid RAG-Based Document Intelligence Chatbot

A production-minded, full-stack **Personal AI Assistant** built with **FastAPI**, **React.js**, **Tailwind CSS**, **ChromaDB**, **SQLite (SQLAlchemy)**, and **Google Gemini AI**.

The application combines two knowledge sources:
1. **Personal Knowledge**: User-uploaded documents (**PDF, DOCX, XLSX, PPTX, CSV, TXT, MD**) indexed into a local ChromaDB vector store.
2. **General Knowledge**: Google Gemini AI (`gemini-2.5-flash`) for general questions, reasoning, and real-world synthesis.

---

## 🌟 Key Architecture & Capabilities

```
                       USER QUERY / DOCUMENT UPLOAD
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                   React.js + Vite Frontend (Port 5173)                 │
│  - Modern Chat Interface with Markdown & Citations Accordion           │
│  - Document Knowledge Base Manager (Drag & Drop, Chunk & Status Track) │
│  - In-App Settings Modal (Gemini API Key & Model Health Test)          │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Axios REST API
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                     FastAPI Backend (Port 8000)                        │
├──────────────────────────────┬─────────────────────────────────────────┤
│    Document Processors       │          Hybrid AI & RAG Engine         │
│  - PyMuPDF (PDF + OCR flag)  │  - Gemini Embeddings (text-embedding)   │
│  - python-docx (Word)        │  - ChromaDB Vector Store (Cosine HNSW)  │
│  - python-pptx (PowerPoint)  │  - Relevance Evaluation (Thresholding)  │
│  - pandas/openpyxl (Excel)   │  - Query Intent Router (Hybrid Logic)   │
│  - text/markdown/csv parser  │  - Safe Pandas Spreadsheet Analyzer     │
└──────────────┬───────────────┴────────────────────┬────────────────────┘
               │                                    │
               ▼                                    ▼
┌──────────────────────────────┐     ┌───────────────────────────────────┐
│     SQLite (SQLAlchemy)      │     │         Google Gemini AI          │
│ - documents (SHA256 hashes)  │     │ - gemini-2.5-flash (Responses)    │
│ - document_chunks            │     │ - text-embedding-004 (Embeddings) │
│ - conversations & messages   │     └───────────────────────────────────┘
│ - sources & citations        │
│ - settings (local API keys)  │
└──────────────────────────────┘
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- **Python**: Version 3.10+ (Tested on Python 3.12)
- **Node.js**: Version 18+ (Tested on Node.js v25.8)
- **Google Gemini API Key**: Free from [Google AI Studio](https://aistudio.google.com/app/apikey)

---

### 2. Installation

#### Backend Setup
```bash
cd backend
pip install -r requirements.txt
```

#### Frontend Setup
```bash
cd frontend
npm install
```

---

### 3. Configure Gemini API Key

You can configure your API key in **any of the following 3 ways**:
1. **In the Web App**: Open the app, click the **Settings icon** in the bottom-left sidebar, enter your API key, and click **Save API Key**.
2. **Via `.env` file**: Create a `backend/.env` file:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   GEMINI_CHAT_MODEL=gemini-2.5-flash
   GEMINI_EMBEDDING_MODEL=text-embedding-004
   ```
3. **Via Environment Variable**:
   ```bash
   set GEMINI_API_KEY=your_gemini_api_key_here
   ```

---

### 4. Running the Application

#### Option A: One-Click Launch (Windows)
Double-click:
```bash
run_all.bat
```
This automatically launches both the **FastAPI Backend** (`http://127.0.0.1:8000`) and the **React Vite Frontend** (`http://localhost:5173`).

#### Option B: Manual Startup

**Terminal 1 (Backend)**:
```bash
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 (Frontend)**:
```bash
cd frontend
npm run dev
```

Navigate to: **`http://localhost:5173`**

*(Note: The backend also directly serves the compiled React production bundle at `http://127.0.0.1:8000`)*.

---

## 🎯 Test Scenarios Covered

The application is engineered to handle all 6 primary interaction scenarios:

1. **Document Questions**:
   - *Example*: "Explain the wellness stipend in the HR policy."
   - *Action*: ChromaDB vector search retrieves matching PDF page chunks; Gemini generates the answer with exact page citation (`[Company_HR_Policy_2026.pdf, Page 1]`).
2. **General AI Questions**:
   - *Example*: "What is the difference between React and Angular?"
   - *Action*: Routed to Gemini general knowledge. No fake citations are generated.
3. **Combined Knowledge Questions**:
   - *Example*: "Explain the project specification concept using a real-world tech analogy."
   - *Action*: Retrieves document specification, presents the document facts, and explicitly provides the real-world illustrative analogy.
4. **Excel & Spreadsheet Intelligence**:
   - *Example*: "Calculate total Q1 actual revenue for each region."
   - *Action*: Uses Python Pandas for accurate numerical calculation (Total: `3,420,000.00`; North America: `1,700,000.00`, Europe: `890,000.00`). No arbitrary code execution.
5. **Cross-Document Analysis**:
   - *Example*: "Compare the milestones in Project Titan with the slide presentation."
   - *Action*: Retrieves chunks from multiple documents, compares their contents, and presents structured citations.
6. **Persistent Knowledge**:
   - *Action*: Uploaded documents, chunk records in SQLite, ChromaDB vector indexes, and chat conversation history persist across application restarts.

---

## 🧪 Running the Automated Test Suite

To run the complete verification suite:
```bash
python backend/tests/test_scenarios.py
```

---

## 🔌 REST API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/documents/upload` | Upload & ingest document (PDF, Word, Excel, PPTX, CSV, Text) |
| `GET` | `/api/documents` | List all uploaded documents with chunk count and status |
| `GET` | `/api/documents/{id}` | Get metadata and chunks for a specific document |
| `DELETE` | `/api/documents/{id}` | Delete document, disk file, and ChromaDB embeddings |
| `POST` | `/api/documents/{id}/reprocess` | Clear old embeddings and re-extract document |
| `POST` | `/api/chat` | Send question, execute Hybrid AI routing & RAG response |
| `GET` | `/api/chat/history` | List all saved chat conversations |
| `GET` | `/api/chat/{id}` | Get conversation messages and source citations |
| `DELETE` | `/api/chat/{id}` | Delete a conversation |
| `GET` | `/api/health` | System health check (DB status, vector records, AI readiness) |
| `GET` | `/api/settings` | Retrieve active model configurations |
| `POST` | `/api/settings` | Update settings and API key |
| `GET` | `/api/models/status` | Test Gemini model connectivity |
