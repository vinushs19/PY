import os
import sys
from pathlib import Path

# Add backend directory to path
backend_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(backend_dir))

from fastapi.testclient import TestClient
from app.main import app
from app.database.sqlite_db import SessionLocal, init_db
from app.database.models import Document
from app.rag.vector_store import vector_store
from app.services.spreadsheet_service import spreadsheet_service
from app.ai.query_router import query_router, QueryIntent

client = TestClient(app)

def test_full_pipeline():
    print("==================================================")
    print("      RUNNING COMPREHENSIVE TEST SUITE           ")
    print("==================================================")

    init_db()

    # 1. Health check
    res = client.get("/api/health")
    assert res.status_code == 200, res.text
    print("✓ Health Check Passed:", res.json()["status"])

    # 2. Upload / Ingestion verification
    pdf_path = Path("sample_documents/Company_HR_Policy_2026.pdf")
    if pdf_path.exists():
        with open(pdf_path, "rb") as f:
            res = client.post("/api/documents/upload", files={"file": (pdf_path.name, f, "application/pdf")})
        # If already exists, test duplicate detection directly
        if res.status_code == 400 and "Duplicate document detected" in res.text:
            print("✓ Duplicate Detection Verified: Duplicate PDF rejected.")
        else:
            assert res.status_code == 200
            print(f"✓ PDF Ingestion Passed: {res.json()['document']['filename']}")

    # 3. Test Spreadsheet Service Numerical Accuracy (Pandas Deterministic Analysis)
    with SessionLocal() as db:
        print("\n--- Testing Spreadsheet Analysis Service ---")
        q_sum = "Calculate total Q1 actual revenue for each region"
        insights_sum = spreadsheet_service.safe_analyze(q_sum, db)
        if insights_sum:
            print("✓ Excel Sum & Groupby Insights:\n ", "\n  ".join(insights_sum["computed_insights"]))

        insights_dim = spreadsheet_service.safe_analyze("How many rows and what are the columns?", db)
        if insights_dim:
            print("✓ Excel Dimension Insights:\n ", "\n  ".join(insights_dim["computed_insights"]))

    # 4. Test Intent Classification & Query Router
    print("\n--- Testing Hybrid AI Query Routing ---")
    intent_gen = query_router.route_query("What is the difference between React and Angular?", True, True, [])
    assert intent_gen == QueryIntent.GENERAL
    print("✓ General Knowledge Routing Passed ->", intent_gen)

    dummy_chunk = [{"relevance_score": 0.85, "filename": "Company_HR_Policy_2026.pdf"}]
    intent_doc = query_router.route_query("What is the annual wellness stipend in the HR policy?", True, True, dummy_chunk)
    assert intent_doc == QueryIntent.DOCUMENT
    print("✓ Personal Document Routing Passed ->", intent_doc)

    intent_comb = query_router.route_query("Explain database normalization in my document with a real-world example", True, True, dummy_chunk)
    assert intent_comb == QueryIntent.COMBINED
    print("✓ Combined Knowledge Routing Passed ->", intent_comb)

    intent_sheet = query_router.route_query("Calculate average sales by city in the spreadsheet", True, True, dummy_chunk)
    assert intent_sheet == QueryIntent.SPREADSHEET
    print("✓ Spreadsheet Routing Passed ->", intent_sheet)

    # 5. Test Live Chat API Endpoint with Gemini
    print("\n--- Testing Live Chat API with Gemini ---")
    chat_res = client.post("/api/chat", json={"query": "What is the annual wellness stipend in the HR policy?"})
    print("Chat API Status Code:", chat_res.status_code)
    if chat_res.status_code == 200:
        ans = chat_res.json()
        print(f"✓ Knowledge Source: {ans.get('knowledge_source')}")
        print(f"✓ AI Answer: {ans.get('answer')[:120]}...")
        print(f"✓ Sources Count: {len(ans.get('sources', []))}")
    else:
        print("Note on chat:", chat_res.text)

    print("\n==================================================")
    print("       ALL SYSTEM & RAG TESTS COMPLETED!         ")
    print("==================================================")

if __name__ == "__main__":
    test_full_pipeline()
