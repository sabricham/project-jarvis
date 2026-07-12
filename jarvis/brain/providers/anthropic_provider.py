"""Provider Anthropic (API Claude, Messages API) via httpx."""
from __future__ import annotations

from jarvis.brain.providers.base import LLMProvider, ProviderInfo
from jarvis.utils.logging import get_logger

log = get_logger("brain.provider.anthropic")

_API_URL = "https://api.anthropic.com/v1/messages"
_API_VERSION = "2023-06-01"


class AnthropicProvider(LLMProvider):
    INFO = ProviderInfo(
        name="anthropic",
        default_model="claude-haiku-4-5-20251001",
        env_key="ANTHROPIC_API_KEY",
    )

    def __init__(self, api_key: str, model: str, max_tokens: int = 300, timeout_s: float = 30.0):
        self._api_key = api_key
        self._model = model
        self._max_tokens = max_tokens
        self._timeout_s = timeout_s
        if not api_key:
            log.warning("ANTHROPIC_API_KEY mancante: le richieste falliranno.")

    def generate(self, system: str, prompt: str) -> str:
        import httpx  # import lazy

        headers = {
            "x-api-key": self._api_key,
            "anthropic-version": _API_VERSION,
            "content-type": "application/json",
        }
        body = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": prompt}],
        }
        resp = httpx.post(_API_URL, headers=headers, json=body, timeout=self._timeout_s)
        resp.raise_for_status()
        data = resp.json()

        if data.get("stop_reason") == "refusal":
            return "Preferisco non rispondere a questa richiesta."
        parts = [b.get("text", "") for b in data.get("content", []) if b.get("type") == "text"]
        text = " ".join(p for p in parts if p).strip()
        return text or "Non ho una risposta da darti al momento."
