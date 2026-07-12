"""Provider LLM intercambiabili per il Brain.

Ogni provider implementa `LLMProvider.generate(system, prompt) -> str`. Il Brain
(`RemoteApiBrain`) non sa QUALE LLM sta usando: riceve un provider iniettato dal
composition root (DIP). Aggiungere un motore = aggiungere un file qui + una riga in
`main.build_provider`, senza toccare Core né Brain.

Provider disponibili:
  - anthropic : API Claude (Messages API)
  - gemini    : API Google Gemini (generateContent)
  - local     : endpoint OpenAI-compatibile (Ollama, llama.cpp, LM Studio, vLLM...)
"""
from jarvis.brain.providers.base import LLMProvider, ProviderInfo

__all__ = ["LLMProvider", "ProviderInfo"]
