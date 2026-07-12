"""SkillRegistry: scopre le Skill e instrada un intento verso quella giusta.

Instradamento attuale: matching semplice per parole chiave (ISP/OCP-friendly — ogni
Skill decide da sé con `can_handle`). Con un LLM reale, l'instradamento può passare a
tool/function calling senza cambiare il Core: basta un'altra implementazione di Brain.
"""
from __future__ import annotations

from typing import Sequence

from jarvis.interfaces.skill import Skill
from jarvis.utils.logging import get_logger

log = get_logger("brain.skills")


class SkillRegistry:
    def __init__(self, skills: Sequence[Skill] | None = None):
        self._skills: list[Skill] = list(skills or [])
        log.info("SkillRegistry: %s", [s.name for s in self._skills])

    def register(self, skill: Skill) -> None:
        self._skills.append(skill)

    def find(self, intent: str, entities: dict | None = None) -> Skill | None:
        entities = entities or {}
        for skill in self._skills:
            try:
                if skill.can_handle(intent, entities):
                    return skill
            except Exception:
                log.exception("Errore in can_handle di %s", skill.name)
        return None

    def route(self, intent: str, entities: dict | None = None) -> str | None:
        """Se una Skill gestisce l'intento, la esegue e restituisce il testo; altrimenti None."""
        skill = self.find(intent, entities)
        if skill is None:
            return None
        log.info("Instrado '%s' -> skill '%s'", intent, skill.name)
        return skill.execute(intent, entities or {})
