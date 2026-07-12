"""ExampleSkill: capacità di esempio (saluto/presentazione).

Mostra come aggiungere una nuova capacità senza toccare il Core: si implementa
`Skill` e si registra nel `SkillRegistry` (in main.py). Modello per skill future
(meteo, domotica, calendario, controllo dispositivi...).
"""
from __future__ import annotations

from jarvis.interfaces.skill import Skill

_TRIGGERS = ("chi sei", "come ti chiami", "presentati", "cosa sai fare")


class ExampleSkill(Skill):
    @property
    def name(self) -> str:
        return "about"

    def can_handle(self, intent: str, entities: dict) -> bool:
        text = (intent or "").lower()
        return any(t in text for t in _TRIGGERS)

    def execute(self, intent: str, entities: dict) -> str:
        return (
            "Sono JARVIS, il tuo assistente vocale. Posso rispondere alle tue domande "
            "e attivare capacità come dirti l'ora. Presto ne saprò fare molte di più."
        )
