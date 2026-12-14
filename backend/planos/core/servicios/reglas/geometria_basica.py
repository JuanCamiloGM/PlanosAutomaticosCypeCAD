from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto


class GeometriaBasica:
    """Cálculos planos sin dependencias externas, para que las reglas midan el dibujo."""

    @staticmethod
    def cruza(a: Punto, b: Punto, c: Punto, d: Punto, eps: float = 1e-4) -> bool:
        """True si el segmento c-d corta el interior del segmento a-b (tocar un extremo no cuenta)."""
        rx, ry = b.x - a.x, b.y - a.y
        sx, sy = d.x - c.x, d.y - c.y
        den = rx * sy - ry * sx
        if abs(den) < 1e-12:
            return False  # paralelos
        t = ((c.x - a.x) * sy - (c.y - a.y) * sx) / den
        u = ((c.x - a.x) * ry - (c.y - a.y) * rx) / den
        largo_ab = (rx * rx + ry * ry) ** 0.5
        largo_cd = (sx * sx + sy * sy) ** 0.5
        ta, ua = eps / max(largo_ab, 1e-12), eps / max(largo_cd, 1e-12)
        return ta < t < 1 - ta and -ua <= u <= 1 + ua

    @staticmethod
    def dentro(p: Punto, poligono: list[Punto]) -> bool:
        dentro = False
        n = len(poligono)
        for i in range(n):
            a, b = poligono[i], poligono[(i + 1) % n]
            if (a.y > p.y) != (b.y > p.y):
                x = a.x + (p.y - a.y) * (b.x - a.x) / (b.y - a.y)
                if p.x < x:
                    dentro = not dentro
        return dentro

    @staticmethod
    def iguales(a: Caja, b: Caja, tol: float) -> bool:
        return (abs(a.xmin - b.xmin) <= tol and abs(a.xmax - b.xmax) <= tol
                and abs(a.ymin - b.ymin) <= tol and abs(a.ymax - b.ymax) <= tol)

    @staticmethod
    def solape(a: Caja, b: Caja) -> float:
        """Fracción del área de la caja menor que se superpone con la otra (0 a 1)."""
        w = min(a.xmax, b.xmax) - max(a.xmin, b.xmin)
        h = min(a.ymax, b.ymax) - max(a.ymin, b.ymin)
        if w <= 0 or h <= 0:
            return 0.0
        menor = min(a.ancho * a.alto, b.ancho * b.alto)
        return (w * h) / menor if menor > 0 else 0.0
