from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Ubicacion:
    """Posición asignada a un elemento dentro de una fila de empaque."""

    clave: str
    x: float
    y_sup: float
    fila: int
    desfase: float = 0.0  # cuánto baja respecto al borde superior de la fila (alineación por eje)
