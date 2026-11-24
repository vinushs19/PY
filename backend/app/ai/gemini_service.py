import os
import time
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types
from google.genai.errors import ServerError, ClientError
from app.config import GEMINI_API_KEY, GEMINI_CHAT_MODEL, GEMINI_EMBEDDING_MODEL
from app.database.sqlite_db import SessionLocal, get_setting_value

class GeminiService:
    def __init__(self):
        self._cached_key = None
        self._client = None
        # Models in priority order to fallback seamlessly if one experiences temporary load spikes
        self.fallback_models = [
            GEMINI_CHAT_MODEL,
            "gemini-3.5-flash-lite",
            "gemini-3.5-flash",
            "gemini-3.8-flash",
            "gemini-2.5-flash-lite"
        ]

    def get_api_key(self) -> Optional[str]:
        # 1. Check database setting first
        try:
            with SessionLocal() as db:
                db_key = get_setting_value(db, "api_key")
                if db_key and db_key.strip():
                    return db_key.strip()
        except Exception:
            pass
            
        # 2. Check environment variable
        env_key = os.getenv("GEMINI_API_KEY", "").strip() or GEMINI_API_KEY
        if env_key:
            return env_key
            
        return None

    def get_client(self) -> genai.Client:
        key = self.get_api_key()
        if not key:
            raise ValueError(
                "Gemini API key is not configured. Please set GEMINI_API_KEY in your environment or via the application settings."
            )
        if self._client is None or self._cached_key != key:
            self._client = genai.Client(api_key=key)
            self._cached_key = key
        return self._client

    def is_configured(self) -> bool:
        return bool(self.get_api_key())

    def test_connection(self) -> Dict[str, Any]:
        """Test API key validity and model responsiveness."""
        if not self.is_configured():
            return {"status": "unconfigured", "message": "No API key provided."}
        try:
            client = self.get_client()
            for m in self.fallback_models:
                try:
                    resp = client.models.generate_content(
                        model=m,
                        contents="Ping"
                    )
                    return {
                        "status": "connected",
                        "chat_model": m,
                        "embedding_model": GEMINI_EMBEDDING_MODEL,
                        "response": resp.text.strip() if resp.text else "OK"
                    }
                except (ServerError, ClientError):
                    continue
            return {"status": "error", "message": "All fallback models busy. Please retry in a few moments."}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def generate_chat_response(
        self,
        system_instruction: str,
        user_prompt: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None
    ) -> str:
        """Generate response with system instruction, history, and automated resilience fallback."""
        client = self.get_client()
        
        # Build prompt sequence
        history_text = ""
        if chat_history:
            turns = []
            for m in chat_history[-6:]:
                speaker = "User" if m.get("role") == "user" else "Assistant"
                turns.append(f"{speaker}: {m.get('content')}")
            history_text = "CONVERSATION HISTORY:\n" + "\n".join(turns) + "\n\n"

        full_prompt = (
            f"SYSTEM INSTRUCTIONS:\n{system_instruction}\n\n"
            f"{history_text}"
            f"USER REQUEST:\n{user_prompt}"
        )

        models_to_try = [model] if model else self.fallback_models
        last_error = None

        for m_name in models_to_try:
            for attempt in range(2):
                try:
                    response = client.models.generate_content(
                        model=m_name,
                        contents=full_prompt
                    )
                    if response and response.text:
                        return response.text
                except ServerError as se:
                    # 503 temporary overload -> wait and retry or switch model
                    last_error = se
                    time.sleep(1.0)
                except Exception as e:
                    last_error = e
                    break

        raise RuntimeError(f"Gemini API Error: {str(last_error)}")

gemini_service = GeminiService()
