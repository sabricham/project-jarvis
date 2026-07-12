"""EventBus: pub/sub sincrono, semplice e ispezionabile.

Per un progetto di queste dimensioni un bus sincrono è sufficiente: chi pubblica
invoca direttamente i sottoscrittori. `wait()` blocca il thread principale mentre le
sorgenti girano in background (vedi Orchestrator.run).
"""
from __future__ import annotations

import threading
from collections import defaultdict
from typing import Callable, Type

from jarvis.utils.logging import get_logger

log = get_logger("core.event_bus")


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[type, list[Callable]] = defaultdict(list)
        self._global: list[Callable] = []
        self._stop = threading.Event()

    def subscribe(self, event_type: Type, handler: Callable) -> None:
        """Sottoscrive un handler a uno specifico tipo di evento."""
        self._subscribers[event_type].append(handler)

    def subscribe_all(self, handler: Callable) -> None:
        """Handler invocato per ogni evento (utile per logging/telemetria)."""
        self._global.append(handler)

    def publish(self, event: object) -> None:
        for handler in list(self._subscribers.get(type(event), ())):
            try:
                handler(event)
            except Exception:  # un sottoscrittore non deve rompere il bus
                log.exception("Errore in handler per %s", type(event).__name__)
        for handler in list(self._global):
            try:
                handler(event)
            except Exception:
                log.exception("Errore in handler globale per %s", type(event).__name__)

    # --- controllo del thread principale --------------------------------
    def wait(self) -> None:
        """Blocca finché non viene chiamato `shutdown()` (o Ctrl-C)."""
        try:
            while not self._stop.wait(0.5):
                pass
        except KeyboardInterrupt:
            self.shutdown()

    def shutdown(self) -> None:
        self._stop.set()
