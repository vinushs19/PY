from fastapi.testclient import TestClient
from pathlib import Path
from app.main import app

def run_tests():
    client = TestClient(app)
    
    # 1. Status
    res = client.get("/api/status")
    assert res.status_code == 200
    print("✓ Status endpoint:", res.json())
    
    # 2. Upload test text document
    test_file_path = Path("sample_documents/Customer_Accounts.csv")
    with open(test_file_path, "rb") as f:
        res = client.post("/api/upload", files={"file": ("test_upload.csv", f, "text/csv")})
    assert res.status_code == 200, res.text
    print("✓ Upload endpoint:", res.json()["message"])
    
    # 3. List documents
    res = client.get("/api/documents")
    docs = res.json()["documents"]
    uploaded_doc = next(d for d in docs if d["filename"] == "test_upload.csv")
    print(f"✓ Found uploaded document: {uploaded_doc['filename']} (ID: {uploaded_doc['id']})")
    
    # 4. Delete uploaded test document
    res = client.delete(f"/api/documents/{uploaded_doc['id']}")
    assert res.status_code == 200
    print("✓ Delete endpoint:", res.json()["message"])
    
    print("\nAll automated API tests passed successfully!")

if __name__ == "__main__":
    run_tests()
