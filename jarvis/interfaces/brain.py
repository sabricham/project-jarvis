"""Contratto: il Brain (core cognitivo).

Riceve un'`Interaction` (prompt + contesto) e produce una `Reply` (testo da
pronunciare + eventuale skill usata). L'implementazione attuale è simulata via API
LLM esterna, ma qualunque `Brain` è sostituibile senza toccare il Core (LSP/DIP).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class Interaction:
    prompt: str
    context: dict = field(default_factory=dict)  # ora del giorno, ultimo utente, ecc.


@dataclass
class Reply:
    text: str                      # ciò che JARVIS pronuncerà
    skill_used: str | None = None  # tracciabilità/telemetria


class Brain(ABC):
    @abstractmethod
    def process(self, interaction: Interaction) -> Reply:
        ...
