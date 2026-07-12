"""RandomGreetingProvider: un saluto diverso ad ogni attivazione.

- Sceglie a caso dal pool evitando l'ultima frase usata (no ripetizioni consecutive).
- Può anteporre una formula sensibile all'ora del giorno (context["time_of_day"]).
- Se in `context` c'è "user" (futuro face-ID), saluta col nome.

Percorso di upgrade senza toccare il Core: basta iniettare un altro GreetingProvider
(es. LlmGreetingProvider) al posto di questo.
"""
from __future__ import annotations

import random
from typing import Sequence

from jarvis.interfaces.greeting import GreetingProvider

DEFAULT_POOL = [
    "Ciao a te, sono JARVIS. Come posso aiutarti?",
    "Eccomi. Dimmi pure.",
    "Sono qui. Di cosa hai bisogno?",
    "Salve! JARVIS a tua disposizione.",
    "Ti ascolto.",
    "Pronto quando vuoi.",
]

_TIME_PREFIX = {
    "mattina": "Buongiorno",
    "pomeriggio": "Buon pomeriggio",
    "sera": "Buonasera",
    "notte": "Buonanotte",
}


class RandomGreetingProvider(GreetingProvider):
    def __init__(self, pool: Sequence[str] | None = None, use_time_of_day: bool = False):
        self._pool = list(pool) if pool else list(DEFAULT_POOL)
        if len(self._pool) < 2:
            # con <2 frasi non si può "evitare l'ultima"; duplichiamo per sicurezza
            self._pool = self._pool * 2
        self._use_time = use_time_of_day
        self._last: str | None = None

    def next_greeting(self, context: dict | None = None) -> str:
        context = context or {}
        choices = [g for g in self._pool if g != self._last] or self._pool
        greeting = random.choice(choices)
        self._last = greeting

        user = context.get("user")
        if user:
            greeting = f"Ciao {user}, {greeting[0].lower()}{greeting[1:]}"
        elif self._use_time:
            prefix = _TIME_PREFIX.get(context.get("time_of_day", ""))
            if prefix:
                greeting = f"{prefix}, {greeting[0].lower()}{greeting[1:]}"
        return greeting
