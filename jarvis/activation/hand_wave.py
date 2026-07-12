"""HandWaveSource: attivazione tramite saluto della mano dalla webcam.

Implementa `ActivationSource`. Internamente:
 1. legge i frame dal `CameraService` (non apre il device — §6);
 2. li passa a un `WaveGestureDetector` (`GestureDetector`);
 3. al riconoscimento chiama `on_activation` e applica un cooldown.

Il resto del sistema è ignaro che l'attivazione sia arrivata dalla camera: è lo
stesso `ActivationEvent` della wake word (§8).
"""
from __future__ import annotations

import threading
import time
from typing import Callable

from jarvis.core.events import ActivationEvent
from jarvis.interfaces.activation import ActivationSource
from jarvis.interfaces.vision import GestureDetector
from jarvis.services.camera_service import CameraService
from jarvis.utils.logging import get_logger

log = get_logger("activation.hand_wave")


class HandWaveSource(ActivationSource):
    def __init__(self, camera_service: CameraService, detector: GestureDetector,
                 cooldown_s: float = 5.0, poll_fps: int = 15):
        self._camera = camera_service
        self._detector = detector
        self._cooldown_s = cooldown_s
        self._poll_period = 1.0 / max(1, poll_fps)

        self._on_activation: Callable[[ActivationEvent], None] | None = None
        self._thread: threading.Thread | None = None
        self._running = threading.Event()
        self._paused = threading.Event()
        self._last_fire = 0.0
        self._last_index = -1

    @property
    def name(self) -> str:
        return "hand_wave"

    def start(self, on_activation: Callable[[ActivationEvent], None]) -> None:
        self._on_activation = on_activation
        self._running.set()
        self._thread = threading.Thread(target=self._loop, name="hand-wave", daemon=True)
        self._thread.start()
        log.info("Hand wave attiva (cooldown=%.1fs).", self._cooldown_s)

    def _loop(self) -> None:
        while self._running.is_set():
            time.sleep(self._poll_period)
            if self._paused.is_set():
                continue
            frame = self._camera.latest_frame()
            if frame is None or frame.index == self._last_index:
                continue
            self._last_index = frame.index
            try:
                if self._detector.process_frame(frame):
                    self._fire()
            except Exception:
                log.exception("Errore nel wave detector")

    def _fire(self) -> None:
        now = time.time()
        if now - self._last_fire < self._cooldown_s:
            return
        self._last_fire = now
        if self._on_activation and not self._paused.is_set():
            log.info("Hand wave rilevato!")
            self._on_activation(ActivationEvent(source="hand_wave"))

    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def stop(self) -> None:
        self._running.clear()
