"""Versioned rule data. One file per methodology or rulebook version."""

import tomllib
from importlib.resources import files


def load_rules(name: str) -> dict:
    path = files(__package__) / f"{name}.toml"
    if not path.is_file():
        raise ValueError(f"No rule file for {name}; read that version's PDF before adding one")
    return tomllib.loads(path.read_text(encoding="utf-8"))
