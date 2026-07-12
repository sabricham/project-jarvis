"""Tipi di dato condivisi per audio e video.

`AudioBuffer` e `Frame` sono piccole dataclass usate come "valuta comune" tra le
interfacce (STT, TTS, vision). Sono volutamente *numpy-optional*: la macchina a
stati e gli stub funzionano anche senza numpy/opencv installati. La conversione a
numpy è lazy e importa la libreria solo quando serve davvero.

Nota Python 3.13: il modulo stdlib `audioop` è stato rimosso; qui NON lo usiamo.
Il calcolo dell'energia (RMS) è fatto con numpy quando disponibile, altrimenti con
`struct` puro (fallback lento ma senza dipendenze).
"""
from __future__ import annotations

import io
import struct
import wave
from dataclasses import dataclass, field
from typing import Any


@dataclass
class AudioBuffer:
    """Audio PCM grezzo, little-endian interleaved.

    Attributi:
        data:         byte PCM (per default int16 mono a 16 kHz).
        sample_rate:  frequenza di campionamento in Hz.
        sample_width: byte per campione (2 = int16).
        channels:     numero di canali (1 = mono).
    """

    data: bytes = b""
    sample_rate: int = 16000
    sample_width: int = 2
    channels: int = 1

    @property
    def duration_s(self) -> float:
        frames = len(self.data) // (self.sample_width * self.channels)
        return frames / float(self.sample_rate) if self.sample_rate else 0.0

    @property
    def num_frames(self) -> int:
        return len(self.data) // (self.sample_width * self.channels)

    # --- WAV (stdlib, nessuna dipendenza) -------------------------------
    def to_wav_bytes(self) -> bytes:
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(self.channels)
            wf.setsampwidth(self.sample_width)
            wf.setframerate(self.sample_rate)
            wf.writeframes(self.data)
        return buf.getvalue()

    def write_wav(self, path: str) -> None:
        with open(path, "wb") as fh:
            fh.write(self.to_wav_bytes())

    @classmethod
    def from_wav_bytes(cls, raw: bytes) -> "AudioBuffer":
        with wave.open(io.BytesIO(raw), "rb") as wf:
            return cls(
                data=wf.readframes(wf.getnframes()),
                sample_rate=wf.getframerate(),
                sample_width=wf.getsampwidth(),
                channels=wf.getnchannels(),
            )

    @classmethod
    def from_wav_file(cls, path: str) -> "AudioBuffer":
        with open(path, "rb") as fh:
            return cls.from_wav_bytes(fh.read())

    # --- numpy (lazy) ---------------------------------------------------
    def to_numpy(self):
        import numpy as np  # import lazy: non richiesto in modalità stub

        dtype = {1: np.int8, 2: np.int16, 4: np.int32}[self.sample_width]
        arr = np.frombuffer(self.data, dtype=dtype)
        if self.channels > 1:
            arr = arr.reshape(-1, self.channels)
        return arr

    @classmethod
    def from_numpy(cls, arr, sample_rate: int = 16000) -> "AudioBuffer":
        import numpy as np  # noqa: F401

        return cls(
            data=arr.astype("<i2").tobytes() if arr.dtype.itemsize != 2 else arr.tobytes(),
            sample_rate=sample_rate,
            sample_width=2,
            channels=1 if arr.ndim == 1 else arr.shape[1],
        )

    def rms(self) -> float:
        """Energia RMS del buffer (per VAD fallback basato su soglia)."""
        if not self.data:
            return 0.0
        try:
            import numpy as np

            arr = np.frombuffer(self.data, dtype=np.int16).astype(np.float64)
            return float(np.sqrt(np.mean(arr * arr))) if arr.size else 0.0
        except Exception:
            # fallback puro-stdlib
            count = len(self.data) // 2
            if count == 0:
                return 0.0
            samples = struct.unpack("<%dh" % count, self.data[: count * 2])
            return (sum(s * s for s in samples) / count) ** 0.5


@dataclass
class Frame:
    """Un fotogramma video. `image` è tipicamente un ndarray HxWx3 (BGR, OpenCV).

    Mantenuto generico (`Any`) per non forzare l'import di numpy/opencv negli stub.
    """

    image: Any = None
    width: int = 0
    height: int = 0
    index: int = 0
    ts: float = 0.0
    meta: dict = field(default_factory=dict)
