"""RemoteApiBrain: il core cognitivo, agnostico al provider LLM.

Instradamento:
  1. Prima interroga il SkillRegistry: se una Skill gestisce l'intento, la esegue
     (nessuna chiamata di rete). Copre §11.3 "capacità" con matching semplice.
  2. Altrimenti delega la generazione a un `LLMProvider` iniettato (Anthropic,
     Gemini, o un endpoint locale). Il Brain NON conosce il motore: cambiarlo è una
     scelta di config/CLI risolta nel composition root (DIP).

Il nome "RemoteApiBrain" resta per compatibilità (`brain.impl: remote_api`), ma la
classe funziona con qualunque provider, anche locale.
"""
from __future__ import annotations

from jarvis.brain.providers.base import LLMProvider
from jarvis.interfaces.brain import Brain, Interaction, Reply
from jarvis.utils.logging import get_logger

log = get_logger("brain.remote_api")

_DEFAULT_SYSTEM = (
    "Sei JARVIS, un assistente vocale in italiano. Rispondi in modo breve, naturale e "
    "parlato (1-2 frasi), adatto a essere letto ad alta voce. Niente elenchi, niente "
    "markdown, niente emoji."
)


class RemoteApiBrain(Brain):
    def __init__(
        self,
        provider: LLMProvider,
        system_prompt: str = "",
        registry=None,
    ):
        self._provider = provider
        self._system = system_prompt.strip() or _DEFAULT_SYSTEM
        self._registry = registry
        log.info("Brain attivo con provider=%s", type(provider).__name__)

    def process(self, interaction: Interaction) -> Reply:
        prompt = (interaction.prompt or "").strip()
        if not prompt:
            return Reply(text="Non ho sentito nulla. Riprova pure.")

        # 1) instradamento verso una Skill (nessuna rete)
        if self._registry is not None:
            skill_text = self._registry.route(prompt, interaction.context)
            if skill_text is not None:
                skill = self._registry.find(prompt, interaction.context)
                return Reply(text=skill_text, skill_used=skill.name if skill else None)

        # 2) altrimenti delega al provider LLM
        try:
            text = self._provider.generate(self._system, prompt)
            return Reply(text=text)
        except Exception:
            log.exception("Chiamata al provider LLM fallita")
            return Reply(text="Scusa, ho avuto un problema a elaborare la risposta.")
