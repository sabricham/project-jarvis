"""Stati della macchina e contesto di conversazione."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto


class State(Enum):
    IDLE = auto()
    GREETING = auto()
    CAPTURING = auto()
    THINKING = auto()
    RESPONDING = auto()


@dataclass
class ConversationContext:
    """Contesto passato al Brain e al GreetingProvider.

    Popolato dall'Orchestrator (ora del giorno) e, in futuro, da altri consumatori
    (es. face-ID che scrive `user`). Vive per l'intero ciclo di una conversazione.
    """

    time_of_day: str = ""          # "mattina" | "pomeriggio" | "sera" | "notte"
    user: str | None = None        # nome utente (futuro face-ID)
    last_source: str | None = None  # sorgente dell'ultima attivazione
    extra: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        d = {"time_of_day": self.time_of_day, "last_source": self.last_source}
        if self.user:
            d["user"] = self.user
        d.update(self.extra)
        return d
