"""EchoBrain: Brain fittizio per testare il flusso senza rete/API.

Restituisce una risposta deterministica basata sul prompt. Utile in modalità stub.
"""
from __future__ import annotations

from jarvis.interfaces.brain import Brain, Interaction, Reply
from jarvis.utils.logging import get_logger

log = get_logger("brain.echo")


class EchoBrain(Brain):
    def process(self, interaction: Interaction) -> Reply:
        prompt = (interaction.prompt or "").strip()
        if not prompt:
            return Reply(text="Non ho sentito nulla. Riprova pure.")
        return Reply(text=f"Hai detto: {prompt}.")
