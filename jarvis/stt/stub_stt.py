"""Stub di cattura audio e STT: nessun hardware, utili per testare la macchina a stati.

- `StubAudioCapture` simula la registrazione (attesa breve) e restituisce un buffer vuoto.
- `StubSTT` restituisce un prompt fisso/configurabile.
"""
from __future__ import annotations

import time

from jarvis.interfaces.stt import AudioCapture, SpeechToText
from jarvis.utils.audio import AudioBuffer
from jarvis.utils.logging import get_logger

log = get_logger("stt.stub")


class StubAudioCapture(AudioCapture):
    def __init__(self, fake_duration_s: float = 0.5):
        self._fake_duration_s = fake_duration_s

    def capture_until_silence(self, silence_timeout_s: float = 3.0) -> AudioBuffer:
        log.info("[stub] cattura audio (~%.1fs, silence_timeout=%.1fs)", self._fake_duration_s, silence_timeout_s)
        time.sleep(self._fake_duration_s)
        return AudioBuffer(data=b"", sample_rate=16000)


class StubSTT(SpeechToText):
    def __init__(self, fixed_text: str = "che ore sono"):
        self._fixed_text = fixed_text

    def transcribe(self, audio: AudioBuffer) -> str:
        log.info("[stub] trascrizione -> %r", self._fixed_text)
        return self._fixed_text
