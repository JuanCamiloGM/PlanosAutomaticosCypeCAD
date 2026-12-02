from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Colocacion:
    clave: str
    hoja: int
    x: float
    y_sup: float
    excede: bool
