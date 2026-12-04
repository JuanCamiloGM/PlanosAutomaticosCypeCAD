from __future__ import annotations

from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.tipos.tipo_entidad import TipoEntidad


class BuscadorCorte:
    """Busca una altura donde se pueda "cortar" un despiece para estirarlo (STRETCH).

    Un corte es válido si lo único que lo cruza son líneas verticales de las capas elásticas
    (líneas de referencia de cotas y apoyos), que pueden alargarse sin cambiar el diseño. Las
    entidades `fijas` (las secciones, que acompañan a la viga) no bloquean el corte.
    """

    def __init__(self, capas_elasticas: tuple[str, ...], margen: float = 0.02) -> None:
        self._elasticas = set(capas_elasticas)
        self._margen = margen

    def es_elastica(self, e: EntidadDibujo) -> bool:
        if e.capa not in self._elasticas or e.tipo is not TipoEntidad.LINEA or len(e.puntos) != 2:
            return False
        a, b = e.puntos
        return abs(a.x - b.x) < 1e-6 and abs(a.y - b.y) > 1e-6

    def buscar(self, entidades: list[EntidadDibujo], desde: float, hasta: float) -> float | None:
        """Altura de corte entre `desde` y `hasta` (en el hueco libre más grande), o None."""
        lo, hi = min(desde, hasta), max(desde, hasta)
        bloqueos = sorted(
            (e.caja.ymin, e.caja.ymax) for e in entidades
            if e.caja is not None and not self.es_elastica(e) and e.caja.ymax > lo and e.caja.ymin < hi
        )
        huecos, cursor = [], lo
        for y0, y1 in bloqueos:
            if y0 > cursor:
                huecos.append((cursor, y0))
            cursor = max(cursor, y1)
        if cursor < hi:
            huecos.append((cursor, hi))
        huecos = [(a, b) for a, b in huecos if b - a > 2 * self._margen]
        if not huecos:
            return None
        a, b = max(huecos, key=lambda h: h[1] - h[0])
        return (a + b) / 2

    def cruzan(self, entidades: list[EntidadDibujo], y: float) -> list[EntidadDibujo]:
        return [e for e in entidades if self.es_elastica(e) and e.caja.ymin < y < e.caja.ymax]
