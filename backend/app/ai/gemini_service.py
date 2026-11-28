import os
import time
from datetime import datetime
from typing import List, Dict, Any, Optional
from google import genai
from google.genai import types
from google.genai.errors import ServerError, ClientError
from app.config import GEMINI_API_KEY, GEMINI_CHAT_MODEL, GEMINI_EMBEDDING_MODEL
from app.database.sqlite_db import SessionLocal, get_setting_value, set_setting_value

DEFAULT_DAILY_QUOTA = 1_000_000  # Default free-tier estimate: 1M tokens/day

class GeminiService:
    def __init__(self):
        self._cached_key = None
        self._client = None
        self.fallback_models = [
            GEMINI_CHAT_MODEL,
            "gemini-3.5-flash-lite",
            "gemini-3.5-flash",
            "gemini-3.8-flash",
            "gemini-2.5-flash-lite"
        ]

    def _mask_key(self, key: Optional[str]) -> str:
        if not key:
            return ""
        if len(key) <= 8:
            return "••••••••"
        return f"{key[:6]}...{key[-4:]}"

    def get_api_keys(self) -> Dict[str, Any]:
        """Fetch primary, fallback keys, and active slot from DB/env."""
        primary = None
        fallback = None
        active_slot = "primary"

        try:
            with SessionLocal() as db:
                primary = get_setting_value(db, "primary_api_key") or get_setting_value(db, "api_key")
                fallback = get_setting_value(db, "fallback_api_key")
                active_slot = get_setting_value(db, "active_key_slot", "primary")
        except Exception:
            pass

        # Environment fallback for primary
        if not primary:
            env_key = os.getenv("GEMINI_API_KEY", "").strip() or GEMINI_API_KEY
            if env_key:
                primary = env_key

        return {
            "primary": primary.strip() if primary else None,
            "fallback": fallback.strip() if fallback else None,
            "active_slot": active_slot if active_slot in ["primary", "fallback"] else "primary"
        }

    def get_api_key(self) -> Optional[str]:
        """Return the currently active API key (primary or fallback)."""
        keys = self.get_api_keys()
        active_slot = keys["active_slot"]
        active_key = keys.get(active_slot)

        if not active_key and active_slot == "fallback":
            active_key = keys.get("primary")
        elif not active_key:
            active_key = keys.get("fallback")

        return active_key

    def set_active_slot(self, slot: str):
        if slot in ["primary", "fallback"]:
            try:
                with SessionLocal() as db:
                    set_setting_value(db, "active_key_slot", slot)
                self._cached_key = None
                self._client = None
            except Exception as e:
                print(f"Error updating active key slot: {e}")

    def switch_to_fallback(self) -> bool:
        """Switch to fallback key if available and not already in use."""
        keys = self.get_api_keys()
        if keys.get("fallback") and keys["active_slot"] != "fallback":
            print("⚠️ Rate limit / quota reached on Primary key! Switching to Fallback API key.")
            self.set_active_slot("fallback")
            return True
        return False

    def get_client(self, api_key_override: Optional[str] = None) -> genai.Client:
        key = api_key_override or self.get_api_key()
        if not key:
            raise ValueError(
                "Gemini API key is not configured. Please set GEMINI_API_KEY or configure a Primary / Fallback key in Settings."
            )
        if api_key_override:
            return genai.Client(api_key=key)

        if self._client is None or self._cached_key != key:
            self._client = genai.Client(api_key=key)
            self._cached_key = key
        return self._client

    def is_configured(self) -> bool:
        return bool(self.get_api_key())

    # ── Token Tracking ────────────────────────────────────────────────────────
    def record_tokens(self, prompt_tokens: int = 0, response_tokens: int = 0, total_tokens: int = 0):
        """Persist token consumption to SQLite settings."""
        if total_tokens <= 0:
            total_tokens = prompt_tokens + response_tokens
        if total_tokens <= 0:
            return

        today_str = datetime.utcnow().strftime("%Y-%m-%d")

        try:
            with SessionLocal() as db:
                current_total = int(get_setting_value(db, "token_total_used", "0"))
                current_prompt = int(get_setting_value(db, "token_prompt_used", "0"))
                current_resp = int(get_setting_value(db, "token_response_used", "0"))

                last_date = get_setting_value(db, "token_last_date", today_str)
                if last_date != today_str:
                    today_used = 0
                else:
                    today_used = int(get_setting_value(db, "token_today_used", "0"))

                # Increment
                set_setting_value(db, "token_total_used", str(current_total + total_tokens))
                set_setting_value(db, "token_prompt_used", str(current_prompt + prompt_tokens))
                set_setting_value(db, "token_response_used", str(current_resp + response_tokens))
                set_setting_value(db, "token_today_used", str(today_used + total_tokens))
                set_setting_value(db, "token_last_date", today_str)
        except Exception as e:
            print(f"Warning: Failed to record token usage: {e}")

    def get_token_stats(self) -> Dict[str, Any]:
        """Retrieve token counts, pending allowance, and key slots."""
        today_str = datetime.utcnow().strftime("%Y-%m-%d")
        keys = self.get_api_keys()

        try:
            with SessionLocal() as db:
                total_used = int(get_setting_value(db, "token_total_used", "0"))
                prompt_used = int(get_setting_value(db, "token_prompt_used", "0"))
                resp_used = int(get_setting_value(db, "token_response_used", "0"))
                quota_limit = int(get_setting_value(db, "token_quota_limit", str(DEFAULT_DAILY_QUOTA)))

                last_date = get_setting_value(db, "token_last_date", today_str)
                if last_date != today_str:
                    today_used = 0
                else:
                    today_used = int(get_setting_value(db, "token_today_used", "0"))
        except Exception:
            total_used = 0
            prompt_used = 0
            resp_used = 0
            today_used = 0
            quota_limit = DEFAULT_DAILY_QUOTA

        pending_tokens = max(0, quota_limit - today_used)

        return {
            "total_used": total_used,
            "prompt_used": prompt_used,
            "response_used": resp_used,
            "today_used": today_used,
            "quota_limit": quota_limit,
            "pending_tokens": pending_tokens,
            "percent_used": round(min(100.0, (today_used / quota_limit) * 100), 2) if quota_limit > 0 else 0,
            "active_slot": keys["active_slot"],
            "primary_configured": bool(keys["primary"]),
            "fallback_configured": bool(keys["fallback"]),
            "primary_preview": self._mask_key(keys["primary"]),
            "fallback_preview": self._mask_key(keys["fallback"])
        }

    def reset_token_stats(self):
        """Reset token consumption counters."""
        today_str = datetime.utcnow().strftime("%Y-%m-%d")
        try:
            with SessionLocal() as db:
                set_setting_value(db, "token_total_used", "0")
                set_setting_value(db, "token_prompt_used", "0")
                set_setting_value(db, "token_response_used", "0")
                set_setting_value(db, "token_today_used", "0")
                set_setting_value(db, "token_last_date", today_str)
        except Exception as e:
            print(f"Error resetting token stats: {e}")

    # ── Test Connection ───────────────────────────────────────────────────────
    def test_connection(self, api_key_override: Optional[str] = None, slot: Optional[str] = None) -> Dict[str, Any]:
        """Test API key validity and model responsiveness."""
        target_key = api_key_override
        if not target_key and slot:
            keys = self.get_api_keys()
            target_key = keys.get(slot)

        if not target_key:
            target_key = self.get_api_key()

        if not target_key:
            return {"status": "unconfigured", "message": "No API key configured for this slot."}

        try:
            test_client = genai.Client(api_key=target_key)
            for m in self.fallback_models:
                try:
                    resp = test_client.models.generate_content(
                        model=m,
                        contents="Ping"
                    )
                    return {
                        "status": "connected",
                        "chat_model": m,
                        "embedding_model": GEMINI_EMBEDDING_MODEL,
                        "response": resp.text.strip() if resp.text else "OK"
                    }
                except (ServerError, ClientError) as err:
                    err_str = str(err).lower()
                    if "429" in err_str or "quota" in err_str or "resource_exhausted" in err_str:
                        return {"status": "quota_exceeded", "message": f"Quota limit reached (429) for model {m}"}
                    continue
            return {"status": "error", "message": "All fallback models busy or unavailable. Please retry shortly."}
        except Exception as e:
            err_msg = str(e)
            if "429" in err_msg or "quota" in err_msg.lower():
                return {"status": "quota_exceeded", "message": f"Quota Exceeded: {err_msg}"}
            return {"status": "error", "message": err_msg}

    # ── Chat Generation ───────────────────────────────────────────────────────
    def generate_chat_response(
        self,
        system_instruction: str,
        user_prompt: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
        model: Optional[str] = None
    ) -> str:
        """Generate response with automated quota failover to fallback key."""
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

        # Outer loop allows 1 retry across keys if rate limited and fallback exists
        key_attempts = 2 if self.get_api_keys().get("fallback") else 1

        for _ in range(key_attempts):
            client = self.get_client()

            for m_name in models_to_try:
                for attempt in range(2):
                    try:
                        response = client.models.generate_content(
                            model=m_name,
                            contents=full_prompt
                        )
                        if response and response.text:
                            # Record token consumption
                            usage = getattr(response, "usage_metadata", None)
                            if usage:
                                p_tokens = getattr(usage, "prompt_token_count", 0) or 0
                                c_tokens = getattr(usage, "candidates_token_count", 0) or 0
                                t_tokens = getattr(usage, "total_token_count", 0) or (p_tokens + c_tokens)
                                self.record_tokens(p_tokens, c_tokens, t_tokens)
                            else:
                                # Estimate: ~1 token per 4 characters
                                est_tokens = max(1, len(full_prompt + response.text) // 4)
                                self.record_tokens(total_tokens=est_tokens)

                            return response.text
                    except ServerError as se:
                        last_error = se
                        time.sleep(1.0)
                    except ClientError as ce:
                        err_str = str(ce).lower()
                        # Quota exceeded / 429
                        if "429" in err_str or "quota" in err_str or "resource_exhausted" in err_str:
                            last_error = ce
                            if self.switch_to_fallback():
                                break  # break model loop and retry with fallback key
                        last_error = ce
                        break
                    except Exception as e:
                        last_error = e
                        break

        raise RuntimeError(f"Gemini API Error: {str(last_error)}")

gemini_service = GeminiService()
