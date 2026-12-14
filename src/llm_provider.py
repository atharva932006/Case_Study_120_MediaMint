"""Google Gemini provider abstraction with structured error handling and offline demo fallback."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any


def load_dotenv(env_path: str) -> None:
    """Load key=value pairs from a local .env file into os.environ without overriding existing vars."""
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for raw_line in f:
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, val = line.split("=", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if key and key not in os.environ and val and "your_google_ai_studio" not in val:
                os.environ[key] = val


class ProviderError(RuntimeError):
    """Structured error raised when an AI provider fails or returns invalid output."""

    def __init__(self, code: str, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


@dataclass
class ProviderResponse:
    text: str
    parsed_json: dict[str, Any] | None
    model_name: str
    provider_mode: str  # "GEMINI_LIVE" or "OFFLINE_DEMO"
    latency_ms: float
    error: str | None = None


class BaseLLMProvider:
    """Abstract interface for LLM providers used by the MediaMint pipeline."""

    model_name: str = "unknown"
    provider_mode: str = "UNKNOWN"

    def generate_json(self, prompt_text: str, temperature: float = 0.3) -> ProviderResponse:
        raise NotImplementedError


class GeminiProvider(BaseLLMProvider):
    """Google Gemini REST API provider using GEMINI_API_KEY from environment."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None, timeout: int = 30) -> None:
        self.api_key = (api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")).strip()
        self.model_name = (model_name or os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")).strip()
        self.provider_mode = "GEMINI_LIVE"
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key) and "your_google_ai_studio" not in self.api_key

    def generate_json(self, prompt_text: str, temperature: float = 0.3) -> ProviderResponse:
        if not self.is_configured():
            raise ProviderError("MISSING_API_KEY", "GEMINI_API_KEY is not configured in environment or .env.")

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt_text}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": temperature,
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        t0 = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            if exc.code == 429:
                raise ProviderError("RATE_LIMIT", f"Gemini API rate limit exceeded (HTTP 429): {body}", 429) from exc
            if exc.code in (401, 403):
                raise ProviderError("AUTH_ERROR", f"Gemini API authentication failed (HTTP {exc.code}).", exc.code) from exc
            raise ProviderError("HTTP_ERROR", f"Gemini API HTTP {exc.code}: {body}", exc.code) from exc
        except urllib.error.URLError as exc:
            raise ProviderError("NETWORK_ERROR", f"Network error calling Gemini API: {exc.reason}") from exc
        except TimeoutError as exc:
            raise ProviderError("TIMEOUT", "Gemini API request timed out.") from exc

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        try:
            text = raw["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError("EMPTY_RESPONSE", f"Unexpected Gemini response structure: {raw}") from exc

        try:
            parsed = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ProviderError("INVALID_JSON", f"Gemini returned invalid JSON: {exc}") from exc

        if not isinstance(parsed, dict):
            raise ProviderError("INVALID_JSON_TYPE", "Gemini JSON response must be a JSON object.")

        return ProviderResponse(
            text=text,
            parsed_json=parsed,
            model_name=self.model_name,
            provider_mode=self.provider_mode,
            latency_ms=latency_ms,
        )


class OfflineDemoProvider(BaseLLMProvider):
    """Explicitly labeled local demonstration provider used when GEMINI_API_KEY is absent."""

    def __init__(self) -> None:
        self.model_name = "offline-template-demo"
        self.provider_mode = "OFFLINE_DEMO"

    def generate_json(self, prompt_text: str, temperature: float = 0.3) -> ProviderResponse:
        raise ProviderError(
            "OFFLINE_MODE_ONLY",
            "OfflineDemoProvider is a non-LLM placeholder; use deterministic pipeline helpers.",
        )


def get_provider(env_dir: str | None = None) -> BaseLLMProvider:
    """Return configured GeminiProvider if GEMINI_API_KEY is set, otherwise OfflineDemoProvider."""
    if env_dir:
        load_dotenv(os.path.join(env_dir, ".env"))
    gemini = GeminiProvider()
    if gemini.is_configured():
        return gemini
    return OfflineDemoProvider()
