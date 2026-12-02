from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Ubicacion:
    clave: str
    x: float
    y_sup: float
    fila: int
