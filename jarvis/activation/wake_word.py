"""WakeWordSource: attivazione tramite wake word "JARVIS" (openWakeWord).

Legge i frame dal `MicrophoneService` (non apre il device — §6), li accumula in
chunk da ~80 ms e li passa al modello openWakeWord. Quando lo score supera la soglia,
invoca `on_activation` e applica un cooldown per non ri-triggerare.

openWakeWord usa onnxruntime/tflite: su Python 3.13-aarch64 il wheel potrebbe mancare.
In tal caso l'import fallisce e il composition root salta questa sorgente (il sistema
resta attivabile via hand wave / console). Vedi docs/DEPENDENCIES.md.
"""
from __future__ import annotations

import os
import threading
import time
from typing import Callable

from jarvis.core.events import ActivationEvent
from jarvis.interfaces.activation import ActivationSource
from jarvis.services.microphone_service import MicrophoneService
from jarvis.utils.logging import get_logger

log = get_logger("activation.wake_word")

_CHUNK_SAMPLES = 1280  # ~80 ms a 16 kHz, dimensione consigliata da openWakeWord


class WakeWordSource(ActivationSource):
    def __init__(self, mic_service: MicrophoneService, model: str = "hey_jarvis",
                 threshold: float = 0.5, cooldown_s: float = 3.0):
        self._mic = mic_service
        self._model_name = model
        self._threshold = threshold
        self._cooldown_s = cooldown_s

        self._on_activation: Callable[[ActivationEvent], None] | None = None
        self._thread: threading.Thread | None = None
        self._running = threading.Event()
        self._paused = threading.Event()
        self._last_fire = 0.0
        self._model = None  # inizializzato in start()

    @property
    def name(self) -> str:
        return "wake_word"

    def start(self, on_activation: Callable[[ActivationEvent], None]) -> None:
        # import + caricamento modello qui: se fallisce, l'eccezione risale al
        # composition root che salta la sorgente.
        import numpy as np  # noqa: F401
        from openwakeword.model import Model

        # openWakeWord >=0.4 usa `wakeword_model_paths` (percorsi file), non nomi.
        # Se `model` è un percorso a un .onnx/.tflite lo carichiamo, altrimenti
        # carichiamo i modelli pre-addestrati inclusi (che comprendono "hey_jarvis")
        # e filtriamo lo score sul nome configurato in `_triggered`.
        if os.path.exists(self._model_name):
            self._model = Model(wakeword_model_paths=[self._model_name])
        else:
            self._model = Model()
            log.info("Uso i modelli pre-addestrati inclusi; filtro su '%s'.", self._model_name)

        self._on_activation = on_activation
        self._running.set()
        self._thread = threading.Thread(target=self._loop, name="wakeword", daemon=True)
        self._thread.start()
        log.info("Wake word attiva (modello=%s, soglia=%.2f).", self._model_name, self._threshold)

    def _loop(self) -> None:
        import numpy as np

        q = self._mic.subscribe()
        buf = bytearray()
        chunk_bytes = _CHUNK_SAMPLES * 2
        try:
            while self._running.is_set():
                try:
                    frame = q.get(timeout=1.0)
                except Exception:
                    continue
                if self._paused.is_set():
                    buf.clear()
                    continue
                buf.extend(frame)
                while len(buf) >= chunk_bytes:
                    chunk = bytes(buf[:chunk_bytes])
                    del buf[:chunk_bytes]
                    samples = np.frombuffer(chunk, dtype=np.int16)
                    scores = self._model.predict(samples)
                    if self._triggered(scores):
                        self._fire()
        finally:
            self._mic.unsubscribe(q)

    def _triggered(self, scores: dict) -> bool:
        # se il modello configurato è tra gli score, controlla SOLO quello
        # (evita che "alexa"/"hey_mycroft"/timer ecc. attivino JARVIS)
        key = os.path.splitext(os.path.basename(self._model_name))[0]
        matched = [v for k, v in scores.items() if key in k]
        candidates = matched if matched else list(scores.values())
        return any(v >= self._threshold for v in candidates)

    def _fire(self) -> None:
        now = time.time()
        if now - self._last_fire < self._cooldown_s:
            return
        self._last_fire = now
        if self._on_activation and not self._paused.is_set():
            log.info("Wake word rilevata!")
            self._on_activation(ActivationEvent(source="wake_word"))

    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def stop(self) -> None:
        self._running.clear()
