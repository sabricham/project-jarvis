"""Contratto: rilevatore di gesture dalla webcam."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jarvis.utils.audio import Frame


class GestureDetector(ABC):
    @abstractmethod
    def process_frame(self, frame: Frame) -> bool:
        """True quando la gesture bersaglio (es. wave) è riconosciuta."""
