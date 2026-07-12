"""CameraService: unico proprietario della webcam (§6).

Possiede `/dev/video0` via OpenCV, cattura a bassa risoluzione (~320x240, ~12 fps) in
un thread di background e distribuisce l'ultimo frame ai subscriber. Oggi il solo
consumatore è il wave detector; domani anche face-ID/altre gesture.

Import di OpenCV lazy: se `cv2` non è installato, `start()` solleva un errore chiaro e
il composition root salta la sorgente hand_wave senza bloccare il resto.
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from jarvis.utils.audio import Frame
from jarvis.utils.logging import get_logger

log = get_logger("services.camera")


class CameraService:
    def __init__(self, device: str = "/dev/video0", width: int = 320, height: int = 240, fps: int = 12):
        self._device = device
        self._width = width
        self._height = height
        self._fps = fps

        self._cap = None
        self._thread: Optional[threading.Thread] = None
        self._running = threading.Event()
        self._lock = threading.Lock()
        self._latest: Optional[Frame] = None
        self._index = 0

    def start(self) -> None:
        if self._running.is_set():
            return
        import cv2  # import lazy

        # `/dev/videoN` -> indice numerico per il backend V4L2
        src = self._device
        if isinstance(src, str) and src.startswith("/dev/video"):
            try:
                src = int(src.replace("/dev/video", ""))
            except ValueError:
                pass
        self._cap = cv2.VideoCapture(src, cv2.CAP_V4L2)
        if not self._cap.isOpened():
            self._cap = cv2.VideoCapture(src)  # fallback backend di default
        if not self._cap or not self._cap.isOpened():
            raise RuntimeError(f"Impossibile aprire la webcam {self._device}")

        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)
        self._cap.set(cv2.CAP_PROP_FPS, self._fps)

        self._running.set()
        self._thread = threading.Thread(target=self._loop, name="camera-reader", daemon=True)
        self._thread.start()
        log.info("Webcam avviata (%s, %dx%d @%dfps)", self._device, self._width, self._height, self._fps)

    def _loop(self) -> None:
        import cv2  # noqa: F401

        period = 1.0 / max(1, self._fps)
        while self._running.is_set():
            t0 = time.time()
            ok, image = self._cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            self._index += 1
            frame = Frame(
                image=image,
                width=image.shape[1],
                height=image.shape[0],
                index=self._index,
                ts=time.time(),
            )
            with self._lock:
                self._latest = frame
            # throttle per non saturare la CPU
            dt = time.time() - t0
            if dt < period:
                time.sleep(period - dt)

    def latest_frame(self) -> Optional[Frame]:
        with self._lock:
            return self._latest

    def stop(self) -> None:
        self._running.clear()
        if self._thread:
            self._thread.join(timeout=1.0)
        if self._cap is not None:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None
