"""Contratto comune dei provider LLM.

Un provider trasforma (system, prompt) in testo. Nasconde al Brain il formato HTTP
specifico di ciascun servizio (Anthropic/Gemini/OpenAI-compatibile). È la strategia
sostituibile del §13: cambiare provider non tocca la logica di conversazione.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderInfo:
    """Metadati statici per far scegliere al composition root default sensati."""
    name: str
    default_model: str
    env_key: str            # variabile d'ambiente con la chiave API ("" = nessuna chiave)
    needs_key: bool = True


class LLMProvider(ABC):
    #: metadati di default (sovrascritti nelle sottoclassi)
    INFO: ProviderInfo = ProviderInfo(name="base", default_model="", env_key="")

    @abstractmethod
    def generate(self, system: str, prompt: str) -> str:
        """Restituisce la risposta testuale del modello (già ripulita)."""
        ...
