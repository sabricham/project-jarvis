"""Caricamento configurazione da YAML con accesso a punti (dot-access).

Piccolo wrapper: legge `config.yaml`, espande le variabili d'ambiente nelle stringhe
(es. `${ANTHROPIC_API_KEY}`) e offre `cfg.get("brain.model", default)`.
"""
from __future__ import annotations

import os
import re
from typing import Any

_ENV_RE = re.compile(r"\$\{([^}]+)\}")


def _expand_env(value: Any) -> Any:
    if isinstance(value, str):
        return _ENV_RE.sub(lambda m: os.environ.get(m.group(1), ""), value)
    if isinstance(value, list):
        return [_expand_env(v) for v in value]
    if isinstance(value, dict):
        return {k: _expand_env(v) for k, v in value.items()}
    return value


class Config:
    def __init__(self, data: dict):
        self._data = data or {}

    @classmethod
    def load(cls, path: str) -> "Config":
        import yaml  # dipendenza leggera (pyyaml)

        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        return cls(_expand_env(data))

    def get(self, dotted_key: str, default: Any = None) -> Any:
        node: Any = self._data
        for part in dotted_key.split("."):
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return default
        return node

    def set(self, dotted_key: str, value: Any) -> None:
        """Imposta/sovrascrive un valore (usato per gli override da CLI)."""
        parts = dotted_key.split(".")
        node = self._data
        for part in parts[:-1]:
            nxt = node.get(part)
            if not isinstance(nxt, dict):
                nxt = {}
                node[part] = nxt
            node = nxt
        node[parts[-1]] = value

    def section(self, key: str) -> dict:
        val = self._data.get(key, {})
        return val if isinstance(val, dict) else {}

    @property
    def raw(self) -> dict:
        return self._data
