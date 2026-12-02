from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Punto:
    """Punto 2D en unidades de dibujo (metros en los DWG de CYPE)."""

    x: float
    y: float

    def mas(self, otro: Punto) -> Punto:
        return Punto(self.x + otro.x, self.y + otro.y)

    def menos(self, otro: Punto) -> Punto:
        return Punto(self.x - otro.x, self.y - otro.y)

    def distancia(self, otro: Punto) -> float:
        return math.hypot(self.x - otro.x, self.y - otro.y)

    def cerca(self, otro: Punto, tolerancia: float) -> bool:
        return self.distancia(otro) <= tolerancia
