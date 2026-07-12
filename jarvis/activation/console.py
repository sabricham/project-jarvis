"""ConsoleActivationSource: sorgente di attivazione da tastiera.

Utile per testare l'intero flusso senza wake word né webcam: premere INVIO nel
terminale simula un'attivazione. Implementa `ActivationSource` come qualsiasi altra
sorgente, quindi il Core la tratta in modo identico a wake word / hand wave.
"""
from __future__ import annotations

import sys
import threading
from typing import Callable

from jarvis.core.events import ActivationEvent
from jarvis.interfaces.activation import ActivationSource
from jarvis.utils.logging import get_logger

log = get_logger("activation.console")


class ConsoleActivationSource(ActivationSource):
    def __init__(self, source_name: str = "console"):
        self._source_name = source_name
        self._on_activation: Callable[[ActivationEvent], None] | None = None
        self._thread: threading.Thread | None = None
        self._running = threading.Event()
        self._paused = threading.Event()

    @property
    def name(self) -> str:
        return self._source_name

    def start(self, on_activation: Callable[[ActivationEvent], None]) -> None:
        self._on_activation = on_activation
        self._running.set()
        self._thread = threading.Thread(target=self._loop, name="console-activation", daemon=True)
        self._thread.start()
        log.info("Premi INVIO nel terminale per attivare JARVIS (sorgente '%s').", self._source_name)

    def _loop(self) -> None:
        while self._running.is_set():
            try:
                line = sys.stdin.readline()
            except Exception:
                break
            if line == "":  # EOF (stdin chiuso)
                break
            if self._paused.is_set():
                log.debug("Input console ignorato (in pausa).")
                continue
            if self._on_activation:
                self._on_activation(ActivationEvent(source=self._source_name, meta={"raw": line.strip()}))

    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def stop(self) -> None:
        self._running.clear()
