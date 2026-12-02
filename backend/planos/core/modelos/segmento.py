from __future__ import annotations

from dataclasses import dataclass

from planos.core.modelos.punto import Punto


@dataclass(frozen=True)
class Segmento:
    """Segmento recto entre dos puntos, con el id de la entidad de la que proviene."""

    a: Punto
    b: Punto
    id_origen: str = ""

    @property
    def longitud(self) -> float:
        return self.a.distancia(self.b)

    def es_horizontal(self, tolerancia: float) -> bool:
        return abs(self.a.y - self.b.y) <= tolerancia

    def es_vertical(self, tolerancia: float) -> bool:
        return abs(self.a.x - self.b.x) <= tolerancia
