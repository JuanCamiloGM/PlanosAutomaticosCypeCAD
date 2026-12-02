from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from planos.core.modelos.punto import Punto


@dataclass(frozen=True)
class Caja:
    """Rectángulo alineado a los ejes (bounding box)."""

    xmin: float
    ymin: float
    xmax: float
    ymax: float

    @staticmethod
    def de_puntos(puntos: Iterable[Punto]) -> Caja:
        lista = list(puntos)
        if not lista:
            raise ValueError("No se puede crear una caja sin puntos")
        return Caja(
            min(p.x for p in lista),
            min(p.y for p in lista),
            max(p.x for p in lista),
            max(p.y for p in lista),
        )

    @staticmethod
    def union(cajas: Iterable[Caja]) -> Caja:
        lista = list(cajas)
        if not lista:
            raise ValueError("No se puede unir una lista vacía de cajas")
        return Caja(
            min(c.xmin for c in lista),
            min(c.ymin for c in lista),
            max(c.xmax for c in lista),
            max(c.ymax for c in lista),
        )

    @property
    def ancho(self) -> float:
        return self.xmax - self.xmin

    @property
    def alto(self) -> float:
        return self.ymax - self.ymin

    @property
    def centro(self) -> Punto:
        return Punto((self.xmin + self.xmax) / 2, (self.ymin + self.ymax) / 2)

    @property
    def esquina_inf_izq(self) -> Punto:
        return Punto(self.xmin, self.ymin)

    @property
    def esquina_sup_izq(self) -> Punto:
        return Punto(self.xmin, self.ymax)

    def ampliada(self, margen: float) -> Caja:
        return Caja(self.xmin - margen, self.ymin - margen, self.xmax + margen, self.ymax + margen)

    def desplazada(self, dx: float, dy: float) -> Caja:
        return Caja(self.xmin + dx, self.ymin + dy, self.xmax + dx, self.ymax + dy)

    def contiene_punto(self, p: Punto, tolerancia: float = 0.0) -> bool:
        return (
            self.xmin - tolerancia <= p.x <= self.xmax + tolerancia
            and self.ymin - tolerancia <= p.y <= self.ymax + tolerancia
        )

    def contiene(self, otra: Caja, tolerancia: float = 0.0) -> bool:
        return (
            otra.xmin >= self.xmin - tolerancia
            and otra.ymin >= self.ymin - tolerancia
            and otra.xmax <= self.xmax + tolerancia
            and otra.ymax <= self.ymax + tolerancia
        )

    def se_solapa(self, otra: Caja, tolerancia: float = 0.0) -> bool:
        """True si las cajas comparten área (tocarse en el borde no cuenta si tolerancia es 0)."""
        return not (
            otra.xmin >= self.xmax + tolerancia
            or otra.xmax <= self.xmin - tolerancia
            or otra.ymin >= self.ymax + tolerancia
            or otra.ymax <= self.ymin - tolerancia
        )
