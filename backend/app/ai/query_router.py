import re
from typing import Dict, Any, List
from enum import Enum

class QueryIntent(str, Enum):
    DOCUMENT = "personal"
    GENERAL = "general"
    COMBINED = "combined"
    SPREADSHEET = "spreadsheet"
    CONVERSATION = "conversation"

class QueryRouter:
    def route_query(
        self,
        query: str,
        has_documents: bool,
        has_spreadsheets: bool,
        retrieved_chunks: List[Dict[str, Any]],
        has_conversation_history: bool = False
    ) -> QueryIntent:
        """
        Determine knowledge routing classification based on query semantics,
        retrieval relevance, and document availability.
        """
        clean_q = query.strip()
        q_lower = clean_q.lower()

        # 1. No documents uploaded at all -> purely General Knowledge
        if not has_documents:
            return QueryIntent.GENERAL

        # 2. Conversational greetings / acknowledgements
        conversational_patterns = [
            r'^(hi|hello|hey|good\s+(morning|afternoon|evening)|howdy)\b',
            r'^(thanks|thank\s+you|ok|okay|got\s+it|cool|awesome)\b',
            r'^(what\s+can\s+you\s+do|who\s+are\s+you|help)\b'
        ]
        if any(re.match(p, q_lower) for p in conversational_patterns):
            return QueryIntent.CONVERSATION

        # 3. Spreadsheet Analysis Intent
        spreadsheet_keywords = [
            "calculate", "average", "total sales", "sum of", "highest", "lowest",
            "how many rows", "how many columns", "column names", "missing values",
            "duplicate records", "statistical insight", "breakdown by"
        ]
        if has_spreadsheets and any(k in q_lower for k in spreadsheet_keywords):
            return QueryIntent.SPREADSHEET

        # 4. Explicit requests for Combined Knowledge (Document + External Real-World Example/Industry Standard)
        combined_keywords = [
            "real-world example", "real life example", "compare with industry standard",
            "in the real world", "practical analogy", "explain like i'm 5 using an example"
        ]
        if any(k in q_lower for k in combined_keywords) and retrieved_chunks:
            return QueryIntent.COMBINED

        # 5. Document Query explicit indicators
        doc_explicit_indicators = [
            "in the document", "in my document", "in the pdf", "uploaded file", "policy",
            "according to", "in the report", "what does the document say", "summarize the document",
            "in the presentation", "in the slide", "in the spreadsheet"
        ]
        if any(k in q_lower for k in doc_explicit_indicators):
            if retrieved_chunks:
                return QueryIntent.DOCUMENT
            # If user explicitly asked about a document but none matched, still route as document so system explains lack of matching content
            return QueryIntent.DOCUMENT

        # 6. Evaluation based on Semantic Retrieval Relevance
        if retrieved_chunks:
            top_score = max((c.get("relevance_score", 0.0) for c in retrieved_chunks), default=0.0)
            # High semantic relevance with uploaded documents
            if top_score >= 0.55:
                return QueryIntent.DOCUMENT
            elif top_score >= 0.45:
                # Moderate match - check if question looks general or personal
                general_indicators = [
                    "what is the difference between", "how do i", "explain", "tutorial",
                    "write a program", "react vs", "python code", "history of", "capital of",
                    "who is", "what is", "where is"
                ]
                if any(k in q_lower for k in general_indicators):
                    return QueryIntent.GENERAL
                return QueryIntent.DOCUMENT

        # 7. Default to General Knowledge if no relevant document evidence exists
        return QueryIntent.GENERAL

query_router = QueryRouter()
