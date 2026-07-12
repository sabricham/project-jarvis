"""Contratti: sintesi vocale (text-to-speech) e uscita audio."""
from __future__ import annotations

from abc import ABC, abstractmethod

from jarvis.utils.audio import AudioBuffer


class TextToSpeech(ABC):
    @abstractmethod
    def synthesize(self, text: str) -> AudioBuffer:
        ...


class AudioOutput(ABC):
    @abstractmethod
    def play(self, audio: AudioBuffer) -> None:
        ...
