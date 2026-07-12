"""WaveGestureDetector: riconosce il saluto della mano (wave) con OpenCV.

Strategia (§8), robusta e leggera — niente MediaPipe (spesso senza wheel su Pi/3.13):
 1. Frame differencing tra fotogrammi consecutivi → maschera di movimento.
 2. Centroide del movimento → posizione X normalizzata (0..1).
 3. Finestra scorrevole delle ultime posizioni X con timestamp.
 4. Wave riconosciuto quando ci sono >= `min_reversals` inversioni orizzontali
    (oscillazione dx↔sx) di ampiezza >= `min_amplitude` entro `window_s`.

Isolato dietro `GestureDetector`: sostituibile con una versione MediaPipe senza
toccare `HandWaveSource` né il Core.
"""
from __future__ import annotations

from collections import deque

from jarvis.interfaces.vision import GestureDetector
from jarvis.utils.audio import Frame
from jarvis.utils.logging import get_logger

log = get_logger("perception.wave")


class WaveGestureDetector(GestureDetector):
    def __init__(self, min_reversals: int = 3, window_s: float = 1.5,
                 min_amplitude: float = 0.06, motion_threshold: int = 25,
                 min_motion_area: int = 300):
        self._min_reversals = min_reversals
        self._window_s = window_s
        self._min_amplitude = min_amplitude
        self._motion_threshold = motion_threshold
        self._min_motion_area = min_motion_area

        self._prev_gray = None
        self._positions: deque = deque()  # (ts, x_norm)

    def process_frame(self, frame: Frame) -> bool:
        import cv2
        import numpy as np

        image = frame.image
        if image is None:
            return False
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (7, 7), 0)

        if self._prev_gray is None:
            self._prev_gray = gray
            return False

        delta = cv2.absdiff(self._prev_gray, gray)
        self._prev_gray = gray
        _, mask = cv2.threshold(delta, self._motion_threshold, 255, cv2.THRESH_BINARY)

        # binaryImage=True → m00 è il NUMERO di pixel in movimento (non ×255)
        m = cv2.moments(mask, binaryImage=True)
        area = m["m00"]
        if area < self._min_motion_area:
            return False  # movimento troppo piccolo (rumore)

        cx = m["m10"] / area  # centroide X in pixel
        x_norm = cx / float(image.shape[1])

        self._positions.append((frame.ts, x_norm))
        self._prune(frame.ts)

        if self._count_reversals() >= self._min_reversals:
            self._positions.clear()  # evita rilevamenti multipli sullo stesso wave
            return True
        return False

    def _prune(self, now: float) -> None:
        while self._positions and now - self._positions[0][0] > self._window_s:
            self._positions.popleft()

    def _count_reversals(self) -> int:
        """Conta le inversioni di direzione orizzontale con ampiezza minima."""
        if len(self._positions) < 3:
            return 0
        reversals = 0
        direction = 0            # +1 verso destra, -1 verso sinistra
        last_extreme = self._positions[0][1]
        for _, x in list(self._positions)[1:]:
            dx = x - last_extreme
            if abs(dx) < self._min_amplitude:
                continue
            new_dir = 1 if dx > 0 else -1
            if direction != 0 and new_dir != direction:
                reversals += 1
            direction = new_dir
            last_extreme = x
        return reversals

    def reset(self) -> None:
        self._prev_gray = None
        self._positions.clear()
