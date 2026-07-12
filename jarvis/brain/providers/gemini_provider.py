"""Provider Google Gemini (API generateContent) via httpx.

Endpoint REST:
  POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent
La chiave si passa nell'header `x-goog-api-key`. Il system prompt va in
`systemInstruction`; il turno utente in `contents`.
"""
from __future__ import annotations

from jarvis.brain.providers.base import LLMProvider, ProviderInfo
from jarvis.utils.logging import get_logger

log = get_logger("brain.provider.gemini")

_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


class GeminiProvider(LLMProvider):
    INFO = ProviderInfo(
        name="gemini",
        default_model="gemini-2.0-flash",
        env_key="GEMINI_API_KEY",
    )

    def __init__(self, api_key: str, model: str, max_tokens: int = 300, timeout_s: float = 30.0):
        self._api_key = api_key
        self._model = model
        self._max_tokens = max_tokens
        self._timeout_s = timeout_s
        if not api_key:
            log.warning("GEMINI_API_KEY mancante: le richieste falliranno.")

    def generate(self, system: str, prompt: str) -> str:
        import httpx  # import lazy

        url = f"{_BASE_URL}/{self._model}:generateContent"
        headers = {
            "x-goog-api-key": self._api_key,
            "content-type": "application/json",
        }
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": self._max_tokens},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}

        resp = httpx.post(url, headers=headers, json=body, timeout=self._timeout_s)
        resp.raise_for_status()
        data = resp.json()

        candidates = data.get("candidates") or []
        if not candidates:
            # es. bloccato dai filtri di sicurezza
            if data.get("promptFeedback", {}).get("blockReason"):
                return "Preferisco non rispondere a questa richiesta."
            return "Non ho una risposta da darti al momento."
        parts = candidates[0].get("content", {}).get("parts", [])
        text = " ".join(p.get("text", "") for p in parts if p.get("text")).strip()
        return text or "Non ho una risposta da darti al momento."
