from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.tipos.tipo_entidad import TipoEntidad


class DetectorHojas:
    """Encuentra las hojas de un plano: rectángulos cerrados con la proporción del papel.

    Sirve para los planos generados y para las entregas anteriores del usuario (que pueden
    estar en otras unidades): no depende del tamaño, solo de la proporción. Se queda con los
    rectángulos más grandes y descarta los que están dentro de otro (el marco interno).
    """

    def __init__(self, proporcion: float, tolerancia: float = 0.04, fraccion_minima: float = 0.85) -> None:
        self._proporcion = proporcion
        self._tolerancia = tolerancia
        self._fraccion = fraccion_minima

    def detectar(self, entidades: list[EntidadDibujo]) -> list[Caja]:
        candidatas = [c for c in (self._rectangulo(e) for e in entidades) if c is not None]
        if not candidatas:
            return []
        mayor = max(c.ancho for c in candidatas)
        grandes = [c for c in candidatas if c.ancho >= self._fraccion * mayor]
        unicas: list[Caja] = []
        for c in sorted(grandes, key=lambda k: -k.ancho * k.alto):
            tol = 0.01 * c.ancho
            if not any(u.contiene(c, tol) for u in unicas):
                unicas.append(c)
        fila = 0.5 * min(c.alto for c in unicas)
        return sorted(unicas, key=lambda c: (round(-c.ymax / fila), c.xmin))

    def _rectangulo(self, e: EntidadDibujo) -> Caja | None:
        if e.tipo is not TipoEntidad.POLILINEA or not e.cerrada or e.caja is None or not 4 <= len(e.puntos) <= 5:
            return None
        c = e.caja
        if c.alto <= 0:
            return None
        tol = 0.002 * max(c.ancho, c.alto)
        en_esquinas = all(
            (abs(p.x - c.xmin) < tol or abs(p.x - c.xmax) < tol) and (abs(p.y - c.ymin) < tol or abs(p.y - c.ymax) < tol)
            for p in e.puntos
        )
        if not en_esquinas:
            return None
        return c if abs(c.ancho / c.alto - self._proporcion) <= self._tolerancia * self._proporcion else None
