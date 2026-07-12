"""TimeSkill: dice l'ora corrente. Prima capacità di esempio (§7/§11)."""
from __future__ import annotations

from datetime import datetime

from jarvis.interfaces.skill import Skill

_TRIGGERS = ("che ore sono", "che ora", "l'ora", "orario", "ora è")


class TimeSkill(Skill):
    @property
    def name(self) -> str:
        return "time"

    def can_handle(self, intent: str, entities: dict) -> bool:
        text = (intent or "").lower()
        return any(t in text for t in _TRIGGERS)

    def execute(self, intent: str, entities: dict) -> str:
        now = datetime.now()
        return f"Sono le {now.hour} e {now.minute:02d}."
