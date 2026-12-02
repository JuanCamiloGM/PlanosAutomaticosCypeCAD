from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Portico:
    etiqueta: str
    ids: tuple[str, ...]
    vigas: tuple[str, ...]
