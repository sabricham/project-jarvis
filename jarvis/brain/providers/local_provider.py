"""Provider locale OpenAI-compatibile via httpx.

Copre gli agenti AI eseguiti in locale che espongono l'API `/chat/completions` in
stile OpenAI: Ollama (`http://localhost:11434/v1`), llama.cpp server, LM Studio,
vLLM, ecc. Nessuna chiave richiesta di default (config `brain.api_key` se il tuo
endpoint la vuole).

Config rilevante:
  brain.base_url : URL base dell'endpoint (default Ollama)
  brain.model    : nome del modello servito (es. "llama3.1", "qwen2.5:7b")
  brain.api_key  : opzionale (Bearer token) se l'endpoint lo richiede
"""
from __future__ import annotations

from jarvis.brain.providers.base import LLMProvider, ProviderInfo
from jarvis.utils.logging import get_logger

log = get_logger("brain.provider.local")

_DEFAULT_BASE_URL = "http://localhost:11434/v1"  # Ollama


class LocalProvider(LLMProvider):
    INFO = ProviderInfo(
        name="local",
        default_model="llama3.1",
        env_key="OPENAI_API_KEY",   # usato solo se presente; l'endpoint locale di solito non lo richiede
        needs_key=False,
    )

    def __init__(
        self,
        model: str,
        base_url: str = _DEFAULT_BASE_URL,
        api_key: str = "",
        max_tokens: int = 300,
        timeout_s: float = 120.0,   # i modelli locali su Pi possono essere lenti
    ):
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._max_tokens = max_tokens
        self._timeout_s = timeout_s
        log.info("LocalProvider: %s @ %s", model, self._base_url)

    def generate(self, system: str, prompt: str) -> str:
        import httpx  # import lazy

        headers = {"content-type": "application/json"}
        if self._api_key:
            headers["authorization"] = f"Bearer {self._api_key}"

        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        body = {
            "model": self._model,
            "messages": messages,
            "max_tokens": self._max_tokens,
            "stream": False,
        }
        resp = httpx.post(
            f"{self._base_url}/chat/completions",
            headers=headers,
            json=body,
            timeout=self._timeout_s,
        )
        resp.raise_for_status()
        data = resp.json()

        choices = data.get("choices") or []
        if not choices:
            return "Non ho una risposta da darti al momento."
        text = (choices[0].get("message", {}).get("content") or "").strip()
        return text or "Non ho una risposta da darti al momento."
