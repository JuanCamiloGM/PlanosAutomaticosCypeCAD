from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Colocacion:
    """Dónde quedó una pieza al paginar: hoja, posición y si no cupo."""

    clave: str
    hoja: int
    x: float
    y_sup: float
    excede: bool
