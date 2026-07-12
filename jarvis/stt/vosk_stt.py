"""VoskSTT: trascrizione offline con Vosk.

Vosk è leggero, ha wheel aarch64 solidi e funziona interamente offline: buona scelta
su Raspberry Pi 4 / Python 3.13, dove faster-whisper può non avere wheel disponibili.

Richiede un modello scaricato in `model_path` (es. `vosk-model-small-it-0.22`).
Se il modello o la libreria mancano, il costruttore solleva un errore chiaro; il
composition root può ripiegare su `impl: stub`.
"""
from __future__ import annotations

import json
import os

from jarvis.interfaces.stt import SpeechToText
from jarvis.utils.audio import AudioBuffer
from jarvis.utils.logging import get_logger

log = get_logger("stt.vosk")


class VoskSTT(SpeechToText):
    def __init__(self, model_path: str = "models/vosk-it", sample_rate: int = 16000):
        if not os.path.isdir(model_path):
            raise RuntimeError(
                f"Modello Vosk non trovato in '{model_path}'. Scaricalo (vedi setup.sh)."
            )
        from vosk import Model, KaldiRecognizer  # import lazy

        self._sample_rate = sample_rate
        self._model = Model(model_path)
        self._KaldiRecognizer = KaldiRecognizer
        log.info("VoskSTT pronto (modello=%s, rate=%d)", model_path, sample_rate)

    def transcribe(self, audio: AudioBuffer) -> str:
        if not audio.data:
            return ""
        rec = self._KaldiRecognizer(self._model, self._sample_rate)
        rec.SetWords(False)
        rec.AcceptWaveform(audio.data)
        result = json.loads(rec.FinalResult())
        return (result.get("text") or "").strip()
