"""PiperTTS: sintesi vocale locale con Piper.

Piper è veloce, offline e ha buone voci italiane. Lo invochiamo come binario esterno.
Testo su stdin; il WAV viene scritto in un file temporaneo con `-f` e riletto.

Nota versione: `piper-tts` 1.4.x (rewrite) NON scrive su stdout se si omette `-f`
(l'opzione `--output_file -` creerebbe un file chiamato "-"), quindi usiamo un file
temporaneo — approccio robusto e indipendente dalla versione. `-m/--model` vuole il
percorso al file `.onnx` (la voce va scaricata: `python -m piper.download_voices ...`).

Se il binario `piper` o la voce mancano, `synthesize` solleva un errore chiaro; il
composition root può ripiegare su `impl: stub`.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

from jarvis.interfaces.tts import TextToSpeech
from jarvis.utils.audio import AudioBuffer
from jarvis.utils.logging import get_logger

log = get_logger("tts.piper")


class PiperTTS(TextToSpeech):
    def __init__(self, binary: str = "piper", voice: str = "models/it_IT-paola-medium.onnx"):
        self._binary = binary
        self._voice = voice
        self._resolved = shutil.which(binary) or binary
        if not os.path.exists(voice):
            log.warning("Voce Piper non trovata: %s (scaricala, vedi docs/DEPENDENCIES.md)", voice)
        log.info("PiperTTS: binario=%s voce=%s", self._resolved, voice)

    def synthesize(self, text: str) -> AudioBuffer:
        text = (text or "").strip()
        if not text:
            return AudioBuffer(data=b"", sample_rate=22050)

        fd, out_path = tempfile.mkstemp(suffix=".wav", prefix="jarvis_tts_")
        os.close(fd)
        cmd = [self._resolved, "--model", self._voice, "--output_file", out_path]
        try:
            subprocess.run(
                cmd,
                input=text.encode("utf-8"),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                check=True,
            )
            return AudioBuffer.from_wav_file(out_path)
        except FileNotFoundError as exc:
            raise RuntimeError(f"Binario Piper non trovato: {self._binary}") from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"Piper ha fallito: {exc.stderr.decode('utf-8', 'ignore')[:300]}"
            ) from exc
        finally:
            try:
                os.remove(out_path)
            except OSError:
                pass
