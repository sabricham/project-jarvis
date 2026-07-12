"""VadAudioCapture: registra dal MicrophoneService e si ferma dopo N secondi di silenzio.

Legge i frame dal `MicrophoneService` (non apre il device) e usa un VAD per capire
quando l'utente ha finito di parlare.

VAD: usa `webrtcvad` se disponibile (richiede blocchi da 10/20/30 ms a 8/16/32/48 kHz);
altrimenti ricade su un VAD a energia (RMS) puro-Python — meno preciso ma senza
dipendenze native, così la cattura funziona anche se il wheel webrtcvad non installa.
"""
from __future__ import annotations

import time

from jarvis.interfaces.stt import AudioCapture
from jarvis.services.microphone_service import MicrophoneService
from jarvis.utils.audio import AudioBuffer
from jarvis.utils.logging import get_logger

log = get_logger("stt.capture")


class _WebrtcVad:
    def __init__(self, aggressiveness: int, sample_rate: int):
        import webrtcvad

        self._vad = webrtcvad.Vad(aggressiveness)
        self._sample_rate = sample_rate

    def is_speech(self, frame: bytes) -> bool:
        return self._vad.is_speech(frame, self._sample_rate)


class _EnergyVad:
    """Fallback: parlato se l'RMS supera una soglia adattiva sul rumore di fondo."""

    def __init__(self, sample_rate: int):
        self._sample_rate = sample_rate
        self._noise = 200.0  # stima iniziale del rumore di fondo
        self._calibrated = 0

    def is_speech(self, frame: bytes) -> bool:
        rms = AudioBuffer(data=frame, sample_rate=self._sample_rate).rms()
        # calibrazione del rumore sui primi frame
        if self._calibrated < 10:
            self._noise = 0.9 * self._noise + 0.1 * rms
            self._calibrated += 1
        threshold = max(self._noise * 3.0, 350.0)
        return rms > threshold


class VadAudioCapture(AudioCapture):
    def __init__(self, mic_service: MicrophoneService, aggressiveness: int = 2,
                 max_utterance_s: float = 15.0, max_initial_wait_s: float = 8.0):
        self._mic = mic_service
        self._aggressiveness = aggressiveness
        self._max_utterance_s = max_utterance_s
        self._max_initial_wait_s = max_initial_wait_s
        self._frame_s = mic_service.block_ms / 1000.0

        try:
            self._vad = _WebrtcVad(aggressiveness, mic_service.sample_rate)
            log.info("VAD: webrtcvad (aggressiveness=%d)", aggressiveness)
        except Exception as exc:
            self._vad = _EnergyVad(mic_service.sample_rate)
            log.warning("webrtcvad non disponibile (%s) — uso VAD a energia (fallback).", exc)

    def capture_until_silence(self, silence_timeout_s: float = 3.0) -> AudioBuffer:
        q = self._mic.subscribe()
        # svuota eventuali frame vecchi accumulati mentre JARVIS parlava
        self._drain(q)

        frames: list[bytes] = []
        speech_started = False
        silence_run = 0.0
        elapsed = 0.0
        log.info("Cattura avviata (stop dopo %.1fs di silenzio).", silence_timeout_s)
        try:
            while True:
                try:
                    frame = q.get(timeout=1.0)
                except Exception:
                    # nessun frame: il mic potrebbe essere fermo
                    if not speech_started and elapsed >= self._max_initial_wait_s:
                        break
                    continue

                elapsed += self._frame_s
                is_speech = self._vad.is_speech(frame)

                if is_speech:
                    speech_started = True
                    silence_run = 0.0
                    frames.append(frame)
                else:
                    if speech_started:
                        silence_run += self._frame_s
                        frames.append(frame)  # includi la coda di silenzio (più naturale)

                if speech_started and silence_run >= silence_timeout_s:
                    log.info("Rilevato silenzio: fine cattura (%.1fs di audio).", len(frames) * self._frame_s)
                    break
                if not speech_started and elapsed >= self._max_initial_wait_s:
                    log.info("Nessun parlato entro %.1fs: cattura vuota.", self._max_initial_wait_s)
                    break
                if elapsed >= self._max_utterance_s:
                    log.info("Durata massima raggiunta (%.1fs): stop.", self._max_utterance_s)
                    break
        finally:
            self._mic.unsubscribe(q)

        return AudioBuffer(data=b"".join(frames), sample_rate=self._mic.sample_rate)

    @staticmethod
    def _drain(q) -> None:
        try:
            while True:
                q.get_nowait()
        except Exception:
            pass
