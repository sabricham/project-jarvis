"""AlsaAudioOutput: riproduce audio sul jack 3.5mm via `aplay`.

Usa `aplay -D plughw:0,0` (accetta direttamente i nomi ALSA della config). Riceve un
`AudioBuffer`, lo serializza in WAV e lo invia su stdin di aplay: nessuna dipendenza
Python nativa, massima robustezza su Raspberry Pi.
"""
from __future__ import annotations

import shutil
import subprocess

from jarvis.interfaces.tts import AudioOutput
from jarvis.utils.audio import AudioBuffer
from jarvis.utils.logging import get_logger

log = get_logger("tts.output")


class AlsaAudioOutput(AudioOutput):
    def __init__(self, device: str = "default"):
        self._device = device
        if shutil.which("aplay") is None:
            log.warning("'aplay' non trovato: la riproduzione fallirà (installa alsa-utils).")

    def play(self, audio: AudioBuffer) -> None:
        if not audio.data:
            return
        cmd = ["aplay", "-q", "-D", self._device]
        try:
            subprocess.run(
                cmd,
                input=audio.to_wav_bytes(),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                check=True,
            )
        except FileNotFoundError as exc:
            raise RuntimeError("Binario 'aplay' non trovato (installa alsa-utils).") from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(f"aplay ha fallito: {exc.stderr.decode('utf-8', 'ignore')[:300]}") from exc
