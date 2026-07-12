"""Contratto: una capacità (Skill) instradabile dal Brain."""
from __future__ import annotations

from abc import ABC, abstractmethod


class Skill(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def can_handle(self, intent: str, entities: dict) -> bool:
        ...

    @abstractmethod
    def execute(self, intent: str, entities: dict) -> str:
        """Esegue la capacità e restituisce il testo da pronunciare."""
