from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.tipos.tipo_entidad import TipoEntidad


class EmparejadorColumnas:
    """Asocia cada contorno de columna con su nombre (texto más cercano, sin repetir)."""

    def __init__(self, distancia_maxima: float = 1.5) -> None:
        self._max = distancia_maxima

    def emparejar(
        self, contornos: list[EntidadDibujo], nombres: list[EntidadDibujo]
    ) -> tuple[dict[str, Caja], list[str]]:
        cajas = [c.caja for c in contornos if c.tipo is TipoEntidad.POLILINEA and c.caja is not None]
        textos = [(t.texto_plano, t.puntos[0]) for t in nombres if t.tipo.es_texto and t.puntos]
        pares = sorted(
            (self._dist(c, p), i, j)
            for i, c in enumerate(cajas)
            for j, (_, p) in enumerate(textos)
        )
        usadas_c: set[int] = set()
        usados_t: set[int] = set()
        resultado: dict[str, Caja] = {}
        problemas: list[str] = []
        for d, i, j in pares:
            if d > self._max or i in usadas_c or j in usados_t:
                continue
            nombre = textos[j][0]
            if nombre in resultado:
                problemas.append(f"Nombre de columna repetido: {nombre}")
                continue
            resultado[nombre] = cajas[i]
            usadas_c.add(i)
            usados_t.add(j)
        sin_nombre = len(cajas) - len(usadas_c)
        if sin_nombre:
            problemas.append(f"{sin_nombre} columnas sin nombre asociado")
        return resultado, problemas

    @staticmethod
    def _dist(c: Caja, p: Punto) -> float:
        dx = max(c.xmin - p.x, 0.0, p.x - c.xmax)
        dy = max(c.ymin - p.y, 0.0, p.y - c.ymax)
        return (dx * dx + dy * dy) ** 0.5

    @staticmethod
    def traslacion_comun(
        a: dict[str, Caja], b: dict[str, Caja], tolerancia: float
    ) -> tuple[tuple[float, float] | None, list[str], int]:
        """Traslación que lleva las columnas de 'b' sobre las de 'a' con el mismo nombre.

        Exige que todas las columnas comunes den la misma traslación (si no, los dos dibujos
        vienen de versiones distintas del modelo y no se deben combinar)."""
        comunes = sorted(set(a) & set(b))
        if not comunes:
            return None, ["No hay columnas con el mismo nombre en ambos dibujos"], 0
        ref = comunes[0]
        dx = a[ref].centro.x - b[ref].centro.x
        dy = a[ref].centro.y - b[ref].centro.y
        problemas = []
        for n in comunes[1:]:
            ex = a[n].centro.x - b[n].centro.x - dx
            ey = a[n].centro.y - b[n].centro.y - dy
            if abs(ex) > tolerancia or abs(ey) > tolerancia:
                problemas.append(f"{n} desplazada {ex * 1000:.1f} mm, {ey * 1000:.1f} mm respecto a {ref}")
            elif abs(a[n].ancho - b[n].ancho) > tolerancia or abs(a[n].alto - b[n].alto) > tolerancia:
                problemas.append(f"{n} tiene otra sección en el otro dibujo")
        return (dx, dy), problemas, len(comunes)
