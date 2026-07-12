"""MicrophoneService: unico proprietario dello stream del microfono (§6).

Wake word e cattura NON aprono il device: si iscrivono qui e ricevono gli stessi
frame PCM. Un solo consumatore fisico, più lettori logici → nessuna contesa sul mic.

Backend audio: usa `arecord` (ALSA) come default perché:
  - accetta direttamente i nomi ALSA `plughw:X,Y` (come da config);
  - non richiede wheel Python fragili (portaudio/sounddevice) su Pi/Python 3.13;
  - streaming raw a 16 kHz mono int16, ideale per VAD e wake word.

Ogni frame è `bytes` PCM S16_LE mono di `block_ms` millisecondi.
"""
from __future__ import annotations

import queue
import shutil
import subprocess
import threading
from typing import List

from jarvis.utils.logging import get_logger

log = get_logger("services.microphone")


class MicrophoneService:
    def __init__(self, device: str = "default", sample_rate: int = 16000, block_ms: int = 30):
        self._device = device
        self._sample_rate = sample_rate
        self._block_ms = block_ms
        # byte per blocco: campioni * 2 (int16); campioni = rate * ms/1000
        self._block_bytes = int(sample_rate * block_ms / 1000) * 2

        self._subscribers: List[queue.Queue] = []
        self._lock = threading.Lock()
        self._proc: subprocess.Popen | None = None
        self._thread: threading.Thread | None = None
        self._running = threading.Event()

    # --- proprietà utili per i consumatori ------------------------------
    @property
    def sample_rate(self) -> int:
        return self._sample_rate

    @property
    def block_ms(self) -> int:
        return self._block_ms

    @property
    def block_bytes(self) -> int:
        return self._block_bytes

    # --- pub/sub dei frame ----------------------------------------------
    def subscribe(self, maxsize: int = 200) -> queue.Queue:
        """Registra un lettore logico. Restituisce una coda di frame PCM (bytes)."""
        q: queue.Queue = queue.Queue(maxsize=maxsize)
        with self._lock:
            self._subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue) -> None:
        with self._lock:
            if q in self._subscribers:
                self._subscribers.remove(q)

    def _fanout(self, block: bytes) -> None:
        with self._lock:
            subs = list(self._subscribers)
        for q in subs:
            try:
                q.put_nowait(block)
            except queue.Full:
                # il lettore è indietro: scartiamo il frame più vecchio e reinseriamo
                try:
                    q.get_nowait()
                    q.put_nowait(block)
                except queue.Empty:
                    pass

    # --- ciclo di vita ---------------------------------------------------
    def start(self) -> None:
        if self._running.is_set():
            return
        if shutil.which("arecord") is None:
            raise RuntimeError("'arecord' non trovato (installa alsa-utils)")
        cmd = [
            "arecord", "-q",
            "-D", self._device,
            "-f", "S16_LE",
            "-r", str(self._sample_rate),
            "-c", "1",
            "-t", "raw",
        ]
        log.info("Avvio microfono: %s", " ".join(cmd))
        self._proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self._running.set()
        self._thread = threading.Thread(target=self._reader, name="mic-reader", daemon=True)
        self._thread.start()

    def _reader(self) -> None:
        assert self._proc and self._proc.stdout
        stream = self._proc.stdout
        try:
            while self._running.is_set():
                block = stream.read(self._block_bytes)
                if not block:
                    log.warning("Stream microfono terminato inaspettatamente.")
                    break
                if len(block) == self._block_bytes:
                    self._fanout(block)
        except Exception:
            log.exception("Errore nel reader del microfono")

    def stop(self) -> None:
        self._running.clear()
        if self._proc:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=2)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
