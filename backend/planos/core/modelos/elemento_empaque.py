from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Elemento:
    clave: str
    ancho: float
    alto: float
    grupo: str = ""
