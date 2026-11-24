import argparse
import sys
from pathlib import Path
from app.database import init_db, get_all_documents, set_setting, get_setting
from app.rag_engine import ingest_document, answer_user_query
from app.ai_service import ai_service

def main():
    parser = argparse.ArgumentParser(description="Personal AI Assistant CLI - Inbuilt Database & Document RAG")
    parser.add_argument("--init", action="store_true", help="Initialize the database")
    parser.add_argument("--set-key", type=str, help="Set Gemini API Key")
    parser.add_argument("--upload", type=str, help="Path to document to ingest (PDF, Excel, Word, etc.)")
    parser.add_argument("--list-docs", action="store_true", help="List all ingested documents")
    parser.add_argument("--ask", type=str, help="Ask a question against your documents")
    parser.add_argument("--interactive", action="store_true", help="Start interactive chat in terminal")

    args = parser.parse_args()

    init_db()

    if args.set_key:
        set_setting("api_key", args.set_key)
        print("API Key saved to database successfully!")
        return

    if args.upload:
        p = Path(args.upload)
        if not p.exists():
            print(f"Error: File '{args.upload}' does not exist.")
            sys.exit(1)
        print(f"Ingesting '{p.name}'...")
        res = ingest_document(p, p.name)
        print(f"Done! Status: {res.get('status')}, Total Chunks: {res.get('total_chunks')}")
        if res.get("summary"):
            print(f"Summary: {res.get('summary')}")
        return

    if args.list_docs:
        docs = get_all_documents()
        if not docs:
            print("No documents ingested yet.")
            return
        print(f"\n--- Inbuilt Database Documents ({len(docs)}) ---")
        for d in docs:
            print(f"[{d['file_type'].upper()}] {d['filename']} - {d['total_chunks']} chunks - {d['status']}")
        return

    if args.ask:
        print(f"\nQuestion: {args.ask}")
        print("Searching database & generating AI response...\n")
        res = answer_user_query(args.ask)
        print("AI Response:\n" + "="*50)
        print(res["answer"])
        print("="*50)
        if res.get("sources"):
            print("\nSources Cited:")
            for s in res["sources"]:
                print(f" - {s['filename']} ({s['section']})")
        return

    if args.interactive:
        print("\n=== Personal AI Assistant Interactive Terminal ===")
        print("Type 'exit' or 'quit' to end.\n")
        conv_id = None
        while True:
            try:
                user_input = input("You: ").strip()
                if not user_input:
                    continue
                if user_input.lower() in ["exit", "quit"]:
                    print("Goodbye!")
                    break
                print("\nAI is analyzing...", end="\r")
                res = answer_user_query(user_input, conversation_id=conv_id)
                conv_id = res["conversation_id"]
                print(f"\nAI:\n{res['answer']}\n")
                if res.get("sources"):
                    print("Sources: " + ", ".join(f"{s['filename']} [{s['section']}]" for s in res["sources"]))
                print("-" * 50)
            except KeyboardInterrupt:
                print("\nSession ended.")
                break
            except Exception as e:
                print(f"\nError: {e}\n")
        return

    parser.print_help()

if __name__ == "__main__":
    main()
