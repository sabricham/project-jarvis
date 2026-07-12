"""Orchestrator: la macchina a stati del Core.

Dipende ESCLUSIVAMENTE da interfacce astratte (DIP). Non nomina alcuna classe
concreta: le riceve iniettate dal composition root (`main.py`).

Ciclo (guardia sullo stato):
    IDLE --(ActivationRequested)--> GREETING --> CAPTURING --> THINKING
         --> RESPONDING --> IDLE

- In IDLE tutte le ActivationSource sono attive.
- Guard/debounce: se lo stato non è IDLE, un nuovo trigger viene ignorato
  (una wave mentre JARVIS parla non ri-triggera).
- Durante GREETING/CAPTURING/THINKING/RESPONDING le sorgenti sono in pause()
  (niente auto-ascolto, niente barge-in accidentale).
"""
from __future__ import annotations

import threading
from datetime import datetime
from typing import Sequence

from jarvis.core import events
from jarvis.core.event_bus import EventBus
from jarvis.core.state import ConversationContext, State
from jarvis.interfaces.activation import ActivationSource
from jarvis.interfaces.brain import Brain, Interaction
from jarvis.interfaces.greeting import GreetingProvider
from jarvis.interfaces.stt import AudioCapture, SpeechToText
from jarvis.interfaces.tts import AudioOutput, TextToSpeech
from jarvis.utils.logging import get_logger

log = get_logger("core.orchestrator")


class Orchestrator:
    def __init__(
        self,
        sources: Sequence[ActivationSource],
        capture: AudioCapture,
        stt: SpeechToText,
        brain: Brain,
        tts: TextToSpeech,
        output: AudioOutput,
        greeter: GreetingProvider,
        bus: EventBus,
        silence_timeout_s: float = 3.0,
    ) -> None:
        self._sources = list(sources)
        self._capture = capture
        self._stt = stt
        self._brain = brain
        self._tts = tts
        self._output = output
        self._greeter = greeter
        self._bus = bus
        self._silence_timeout_s = silence_timeout_s

        self._state = State.IDLE
        self._lock = threading.Lock()  # serializza gli accessi allo stato

    # --- avvio ----------------------------------------------------------
    def run(self) -> None:
        """Avvia le sorgenti in background e blocca il main thread."""
        log.info("Avvio JARVIS. Sorgenti: %s", [s.name for s in self._sources])
        for s in self._sources:
            s.start(self._on_activation)
        self._to(State.IDLE)
        self._bus.wait()  # thread principale in attesa (fino a shutdown/Ctrl-C)
        self.shutdown()

    def shutdown(self) -> None:
        for s in self._sources:
            try:
                s.stop()
            except Exception:
                log.exception("Errore fermando la sorgente %s", s.name)

    # --- callback di attivazione (invocato dai thread delle sorgenti) ---
    def _on_activation(self, event: events.ActivationEvent) -> None:
        # Guard/debounce: accettiamo un solo ciclo per volta.
        with self._lock:
            if self._state is not State.IDLE:
                log.info("Attivazione da '%s' ignorata (stato=%s)", event.source, self._state.name)
                return
            self._state = State.GREETING  # prenota subito, ancora sotto lock

        log.info("Attivazione accettata da '%s'", event.source)
        self._bus.publish(events.ActivationRequested(source=event.source))
        self._pause_sources()
        try:
            self._handle_cycle(event)
        except Exception:
            log.exception("Errore durante il ciclo di conversazione")
        finally:
            self._to(State.IDLE)
            self._bus.publish(events.ReturnedToIdle())
            self._resume_sources()

    def _handle_cycle(self, event: events.ActivationEvent) -> None:
        ctx = self._build_context(event)

        # GREETING (lo stato è già GREETING, prenotato sotto lock)
        greeting = self._greeter.next_greeting(ctx.as_dict())
        log.info("Saluto: %s", greeting)
        self._output.play(self._tts.synthesize(greeting))
        self._bus.publish(events.GreetingSpoken(text=greeting))

        # CAPTURING
        self._to(State.CAPTURING)
        self._bus.publish(events.CaptureStarted())
        audio = self._capture.capture_until_silence(self._silence_timeout_s)

        # THINKING
        self._to(State.THINKING)
        self._bus.publish(events.ThinkingStarted())
        prompt = self._stt.transcribe(audio)
        log.info("Trascrizione: %r", prompt)
        self._bus.publish(events.TranscriptReady(text=prompt))
        reply = self._brain.process(Interaction(prompt=prompt, context=ctx.as_dict()))
        log.info("Risposta Brain: %r (skill=%s)", reply.text, reply.skill_used)
        self._bus.publish(events.ReplyReady(text=reply.text, skill_used=reply.skill_used))

        # RESPONDING
        self._to(State.RESPONDING)
        self._output.play(self._tts.synthesize(reply.text))
        self._bus.publish(events.SpeechFinished())

    # --- helper ---------------------------------------------------------
    def _build_context(self, event: events.ActivationEvent) -> ConversationContext:
        return ConversationContext(
            time_of_day=self._time_of_day(),
            last_source=event.source,
        )

    @staticmethod
    def _time_of_day() -> str:
        h = datetime.now().hour
        if 5 <= h < 12:
            return "mattina"
        if 12 <= h < 18:
            return "pomeriggio"
        if 18 <= h < 23:
            return "sera"
        return "notte"

    def _to(self, state: State) -> None:
        with self._lock:
            if self._state is not state:
                log.debug("Stato: %s -> %s", self._state.name, state.name)
            self._state = state

    def _pause_sources(self) -> None:
        for s in self._sources:
            try:
                s.pause()
            except Exception:
                log.exception("Errore in pause() di %s", s.name)

    def _resume_sources(self) -> None:
        for s in self._sources:
            try:
                s.resume()
            except Exception:
                log.exception("Errore in resume() di %s", s.name)

    @property
    def state(self) -> State:
        return self._state
