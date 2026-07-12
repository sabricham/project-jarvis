"""Definizioni degli eventi che attraversano l'EventBus.

Gli eventi disaccoppiano i componenti: chi pubblica non conosce chi ascolta.
Servono per logging, debug e futuri consumatori (es. una dashboard) senza toccare
la logica dell'Orchestrator.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ActivationEvent:
    """Emesso da una ActivationSource quando scatta un trigger.

    `source` è il nome logico della sorgente ("wake_word", "hand_wave", "button"...).
    Il resto del sistema è ignaro di *quale* sorgente abbia attivato: è lo stesso evento.
    """

    source: str
    meta: dict = field(default_factory=dict)


# --- Eventi di ciclo di vita (pubblicati dall'Orchestrator) --------------
@dataclass(frozen=True)
class ActivationRequested:
    source: str


@dataclass(frozen=True)
class GreetingSpoken:
    text: str


@dataclass(frozen=True)
class CaptureStarted:
    pass


@dataclass(frozen=True)
class TranscriptReady:
    text: str


@dataclass(frozen=True)
class ThinkingStarted:
    pass


@dataclass(frozen=True)
class ReplyReady:
    text: str
    skill_used: str | None = None


@dataclass(frozen=True)
class SpeechFinished:
    pass


@dataclass(frozen=True)
class ReturnedToIdle:
    pass
