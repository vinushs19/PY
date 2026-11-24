from typing import List, Dict, Any, Optional
from app.ai.gemini_service import gemini_service
from app.ai.query_router import QueryIntent

class ResponseGenerator:
    def generate_response(
        self,
        query: str,
        intent: QueryIntent,
        retrieved_chunks: List[Dict[str, Any]],
        spreadsheet_insights: Optional[Dict[str, Any]] = None,
        chat_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Build contextual prompt for Gemini based on classified query intent,
        execute AI generation, and package sources and knowledge source metadata.
        """
        # 1. SPREADSHEET ANALYSIS
        if intent == QueryIntent.SPREADSHEET and spreadsheet_insights:
            return self._handle_spreadsheet_response(query, spreadsheet_insights, chat_history)

        # 2. GENERAL KNOWLEDGE
        elif intent in [QueryIntent.GENERAL, QueryIntent.CONVERSATION]:
            return self._handle_general_response(query, chat_history)

        # 3. COMBINED KNOWLEDGE
        elif intent == QueryIntent.COMBINED:
            return self._handle_combined_response(query, retrieved_chunks, chat_history)

        # 4. PERSONAL DOCUMENT KNOWLEDGE (Default RAG)
        else:
            return self._handle_document_response(query, retrieved_chunks, chat_history)

    def _handle_spreadsheet_response(
        self,
        query: str,
        insights: Dict[str, Any],
        chat_history: Optional[List[Dict[str, str]]]
    ) -> Dict[str, Any]:
        computed_bullets = "\n".join(f"- {item}" for item in insights.get("computed_insights", []))
        
        system_instruction = (
            "You are an expert Data Analyst and Personal AI Assistant. "
            "You have access to mathematically verified computations calculated directly via Python Pandas on the user's uploaded spreadsheet. "
            "Explain the computed findings clearly and authoritatively. "
            "Do NOT make up numbers or guess alternative calculations. Present the facts, highlight key insights, and answer the user's question directly."
        )

        user_prompt = f"""DATASET NAME: {insights.get('dataset')}
TOTAL ROWS: {insights.get('row_count')} | TOTAL COLUMNS: {insights.get('column_count')}
COLUMNS: {', '.join(insights.get('columns', []))}

VERIFIED PYTHON PANDAS CALCULATIONS:
{computed_bullets}

USER QUESTION:
{query}

Please provide a clear, professional explanation of these calculations for the user."""

        answer_text = gemini_service.generate_chat_response(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            chat_history=chat_history
        )

        sources = [{
            "document_id": None,
            "filename": insights.get("filename"),
            "source_location": f"Sheet: {insights.get('sheet_name')} (Calculated via Pandas)",
            "relevance_score": 1.0,
            "snippet": computed_bullets
        }]

        return {
            "answer": answer_text,
            "knowledge_source": "spreadsheet",
            "sources": sources
        }

    def _handle_general_response(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]]
    ) -> Dict[str, Any]:
        system_instruction = (
            "You are a helpful, intelligent Personal AI Assistant. "
            "Answer the user's query comprehensively and accurately using your general knowledge. "
            "Do NOT claim to be quoting from uploaded personal documents when answering general knowledge questions. "
            "Format your answer clearly with Markdown headings, bullet points, and code blocks where applicable."
        )

        answer_text = gemini_service.generate_chat_response(
            system_instruction=system_instruction,
            user_prompt=query,
            chat_history=chat_history
        )

        return {
            "answer": answer_text,
            "knowledge_source": "general",
            "sources": []  # No fake citations for general questions
        }

    def _handle_combined_response(
        self,
        query: str,
        retrieved_chunks: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]]
    ) -> Dict[str, Any]:
        context_parts = []
        for idx, c in enumerate(retrieved_chunks, start=1):
            context_parts.append(
                f"[Source {idx}: {c.get('filename')} | {c.get('source_location')}]\n{c.get('content')}"
            )
        context_block = "\n\n---\n\n".join(context_parts)

        system_instruction = (
            "You are a Personal AI Assistant capable of synthesizing uploaded document knowledge with broad general AI knowledge. "
            "The user's question requires both their personal document information AND general knowledge (such as real-world examples, analogies, or industry standards). "
            "IMPORTANT RULES:\n"
            "1. First, clearly state and summarize the relevant facts from the uploaded document(s), explicitly citing the document name and section.\n"
            "2. Second, provide the real-world example, comparison, or analogy using your general knowledge, clearly labeling this section as 'Real-World Application / General Context'.\n"
            "3. Clearly distinguish between what is directly in the document and what you are providing as illustrative general knowledge."
        )

        user_prompt = f"""UPLOADED DOCUMENT CONTEXT:
=========================================
{context_block}
=========================================

USER QUESTION:
{query}"""

        answer_text = gemini_service.generate_chat_response(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            chat_history=chat_history
        )

        sources = []
        for c in retrieved_chunks:
            sources.append({
                "document_id": c.get("document_id"),
                "filename": c.get("filename"),
                "source_location": c.get("source_location") or "Document",
                "relevance_score": c.get("relevance_score", 0.0),
                "snippet": c.get("content", "")[:250] + "..."
            })

        return {
            "answer": answer_text,
            "knowledge_source": "combined",
            "sources": sources
        }

    def _handle_document_response(
        self,
        query: str,
        retrieved_chunks: List[Dict[str, Any]],
        chat_history: Optional[List[Dict[str, str]]]
    ) -> Dict[str, Any]:
        if not retrieved_chunks:
            return {
                "answer": (
                    "I searched your uploaded documents in the database, but did not find sufficient relevant information to answer this question. "
                    "You may want to upload the relevant document or rephrase your question."
                ),
                "knowledge_source": "personal",
                "sources": []
            }

        # Check if multiple unique documents are involved (e.g. cross-document comparison)
        unique_docs = list({c.get("filename") for c in retrieved_chunks if c.get("filename")})
        is_multi_doc = len(unique_docs) > 1

        context_parts = []
        for idx, c in enumerate(retrieved_chunks, start=1):
            context_parts.append(
                f"[Source {idx}: {c.get('filename')} | Location: {c.get('source_location')}]\n{c.get('content')}"
            )
        context_block = "\n\n---\n\n".join(context_parts)

        multi_doc_guideline = ""
        if is_multi_doc:
            multi_doc_guideline = (
                "Multiple documents have been retrieved. If the user is asking to compare them, "
                "synthesize their similarities, differences, and key metrics in a structured comparison table or organized sections with citations to each document."
            )

        system_instruction = f"""You are an accurate, highly capable Personal AI Assistant.
Your task is to answer the user's question based strictly on the retrieved document context below.

CRITICAL RULES:
1. Base your answer directly on the provided context information.
2. Cite the exact source document name and location (page number, sheet name, slide number) in your answer (e.g., "[Company_HR_Policy_2026.pdf, Page 1]").
3. Never invent, hallucinate, or fabricate facts, page numbers, or citations.
4. If the context does not contain enough information to fully answer the question, clearly state what information is present and what is missing.
5. Format your output cleanly in Markdown with bold key terms, bullet points, and tables where suitable.
{multi_doc_guideline}"""

        user_prompt = f"""RETRIEVED DOCUMENT CONTEXT:
=========================================
{context_block}
=========================================

USER QUESTION:
{query}"""

        answer_text = gemini_service.generate_chat_response(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            chat_history=chat_history
        )

        sources = []
        for c in retrieved_chunks:
            sources.append({
                "document_id": c.get("document_id"),
                "filename": c.get("filename"),
                "source_location": c.get("source_location") or "Document",
                "relevance_score": c.get("relevance_score", 0.0),
                "snippet": c.get("content", "")[:250] + "..."
            })

        return {
            "answer": answer_text,
            "knowledge_source": "personal",
            "sources": sources
        }

response_generator = ResponseGenerator()
