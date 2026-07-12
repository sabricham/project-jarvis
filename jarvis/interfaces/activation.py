"""Contratto: sorgente di attivazione.

Qualsiasi cosa possa richiedere l'inizio di una conversazione (wake word, hand wave,
pulsante fisico, app, sensore...) implementa questa interfaccia. Il Core ne conosce
solo questo contratto: aggiungere una nuova sorgente non richiede di toccare l'Orchestrator.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from jarvis.core.events import ActivationEvent


class ActivationSource(ABC):
    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def start(self, on_activation: Callable[[ActivationEvent], None]) -> None:
        """Avvia il monitoraggio in background; invoca `on_activation` al trigger."""

    @abstractmethod
    def pause(self) -> None:
        """Sospende temporaneamente (es. mentre JARVIS parla): evita auto-trigger."""

    @abstractmethod
    def resume(self) -> None:
        ...

    @abstractmethod
    def stop(self) -> None:
        ...
