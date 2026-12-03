from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class Elemento:
    clave: str
    ancho: float
    alto: float
    grupo: str = ""
    ancla: float = 0.0  # distancia desde el borde superior al eje de la viga (0 = alinear por arriba)
