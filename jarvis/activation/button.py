"""ButtonSource: attivazione tramite pulsante fisico su GPIO (punto di estensione §11.1).

Cablaggio: BCM17 (pin 11) → pulsante → GND (pin 9), pull-up interno.
Dimostra l'estensibilità del design: aggiungere questa sorgente NON richiede modifiche
all'Orchestrator — implementa `ActivationSource` e si registra in config.yaml.

Richiede `gpiozero` + `lgpio`. Se assenti (o non su Raspberry Pi), l'import fallisce e
il composition root salta la sorgente.
"""
from __future__ import annotations

from typing import Callable

from jarvis.core.events import ActivationEvent
from jarvis.interfaces.activation import ActivationSource
from jarvis.utils.logging import get_logger

log = get_logger("activation.button")


class ButtonSource(ActivationSource):
    def __init__(self, pin: int = 17):
        self._pin = pin
        self._button = None
        self._on_activation: Callable[[ActivationEvent], None] | None = None
        self._paused = False

    @property
    def name(self) -> str:
        return "button"

    def start(self, on_activation: Callable[[ActivationEvent], None]) -> None:
        from gpiozero import Button  # import lazy

        self._on_activation = on_activation
        self._button = Button(self._pin, pull_up=True, bounce_time=0.1)
        self._button.when_pressed = self._pressed
        log.info("Pulsante attivo su GPIO BCM%d.", self._pin)

    def _pressed(self) -> None:
        if self._paused or not self._on_activation:
            return
        log.info("Pulsante premuto!")
        self._on_activation(ActivationEvent(source="button"))

    def pause(self) -> None:
        self._paused = True

    def resume(self) -> None:
        self._paused = False

    def stop(self) -> None:
        if self._button is not None:
            try:
                self._button.close()
            except Exception:
                pass
            self._button = None
