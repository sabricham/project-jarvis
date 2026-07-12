"""Stub di TTS e uscita audio: stampano invece di parlare. Nessun hardware richiesto."""
from __future__ import annotations

import time

from jarvis.interfaces.tts import AudioOutput, TextToSpeech
from jarvis.utils.audio import AudioBuffer
from jarvis.utils.logging import get_logger

log = get_logger("tts.stub")


class StubTTS(TextToSpeech):
    """Non sintetizza audio reale: incapsula il testo nei metadati del buffer."""

    def synthesize(self, text: str) -> AudioBuffer:
        buf = AudioBuffer(data=b"", sample_rate=22050)
        # trasportiamo il testo per lo StubAudioOutput (solo per debug headless)
        buf.__dict__["_text"] = text
        return buf


class StubAudioOutput(AudioOutput):
    def __init__(self, simulate_realtime: bool = False):
        self._simulate_realtime = simulate_realtime

    def play(self, audio: AudioBuffer) -> None:
        text = audio.__dict__.get("_text")
        if text is not None:
            log.info('[stub] 🔊 "%s"', text)
        else:
            log.info("[stub] 🔊 riproduco %.2fs di audio", audio.duration_s)
        if self._simulate_realtime and audio.duration_s:
            time.sleep(min(audio.duration_s, 3.0))
