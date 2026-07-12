"""Contratto: fornitore di saluti (uno diverso ad ogni attivazione)."""
from __future__ import annotations

from abc import ABC, abstractmethod


class GreetingProvider(ABC):
    @abstractmethod
    def next_greeting(self, context: dict | None = None) -> str:
        """Restituisce un saluto DIVERSO ad ogni attivazione."""
