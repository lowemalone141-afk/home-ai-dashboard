"""Minimal client for the xAI Grok API (OpenAI-compatible), standard library only.

Configuration (environment variables):
    XAI_API_KEY   your xAI API key (required for live calls)
    GROK_MODEL    model name, default "grok-4"
    XAI_BASE_URL  API base URL, default "https://api.x.ai/v1"
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

DEFAULT_BASE_URL = "https://api.x.ai/v1"
DEFAULT_MODEL = "grok-4"


class GrokError(RuntimeError):
    """Raised when the Grok API cannot be reached or returns an error."""


class GrokClient:
    def __init__(self, api_key: str | None = None, model: str | None = None,
                 base_url: str | None = None, timeout: float = 60.0) -> None:
        self.api_key = api_key or os.environ.get("XAI_API_KEY")
        self.model = model or os.environ.get("GROK_MODEL", DEFAULT_MODEL)
        self.base_url = (base_url or os.environ.get("XAI_BASE_URL", DEFAULT_BASE_URL)).rstrip("/")
        self.timeout = timeout

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise GrokError("XAI_API_KEY is not set. Get a key at https://console.x.ai")
        req = urllib.request.Request(
            self.base_url + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}",
                     "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:500]
            raise GrokError(f"HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError as exc:
            raise GrokError(f"Network error: {exc.reason}") from exc

    def chat_raw(self, messages: list[dict[str, Any]], temperature: float = 0.3,
                 **extra: Any) -> dict[str, Any]:
        payload = {"model": self.model, "messages": messages, "temperature": temperature}
        payload.update(extra)
        return self._post("/chat/completions", payload)

    def chat(self, messages: list[dict[str, Any]], temperature: float = 0.3, **extra: Any) -> str:
        data = self.chat_raw(messages, temperature=temperature, **extra)
        try:
            return data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise GrokError(f"Unexpected response: {str(data)[:300]}") from exc

    def ask(self, prompt: str, system: str | None = None, **kw: Any) -> str:
        messages: list[dict[str, Any]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages, **kw)
