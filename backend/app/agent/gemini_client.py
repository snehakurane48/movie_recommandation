"""Gemini API client wrapper using environment-based configuration."""

import os
from typing import Optional
import httpx

from ..core.config import settings

_PLACEHOLDER_KEYS = {"", "YOUR_GEMINI_KEY", "your-gemini-key", "changeme"}


class GeminiAPIError(RuntimeError):
    """Raised when an external Gemini API request fails."""


class GeminiClient:
    """Thin async/sync wrapper around Google Gemini REST API."""

    def __init__(self, api_key: Optional[str] = None, timeout: float = 10.0) -> None:
        raw_key = api_key if api_key is not None else (os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY)
        self.api_key = (raw_key or "").strip()
        self.timeout = timeout
        self.endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.0-flash:generateContent"
        )

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key) and self.api_key not in _PLACEHOLDER_KEYS

    def generate_text(self, prompt: str) -> Optional[str]:
        """Generate text from Gemini if configured; returns None when unconfigured."""
        if not self.is_configured:
            return None
        try:
            response = httpx.post(
                self.endpoint,
                params={"key": self.api_key},
                headers={"Content-Type": "application/json"},
                json={"contents": [{"role": "user", "parts": [{"text": prompt}]}]},
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            candidates = data.get("candidates") or []
            if not candidates:
                return None
            parts = candidates[0].get("content", {}).get("parts") or []
            text_chunks = [p.get("text", "") for p in parts if isinstance(p, dict)]
            return "".join(text_chunks).strip() or None
        except httpx.HTTPError as exc:
            raise GeminiAPIError(f"Gemini API request failed: {exc}") from exc
        except Exception as exc:
            raise GeminiAPIError(f"Gemini response parse failed: {exc}") from exc
