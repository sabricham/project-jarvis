"""Contratti: cattura audio e trascrizione (speech-to-text)."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jarvis.utils.audio import AudioBuffer


class AudioCapture(ABC):
    @abstractmethod
    def capture_until_silence(self, silence_timeout_s: float = 3.0) -> AudioBuffer:
        """Registra dal mic finché non rileva `silence_timeout_s` di silenzio."""


class SpeechToText(ABC):
    @abstractmethod
    def transcribe(self, audio: AudioBuffer) -> str:
        ...
