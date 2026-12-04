from __future__ import annotations

import shapely
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto
from planos.core.modelos.segmento import Segmento
from planos.core.tipos.orientacion import Orientacion


class GeometriaPanelesShapely(IGeometriaPaneles):
    """Implementación con shapely."""

    TOLERANCIA_UNION = 0.02  # cierra uniones de vigas que CYPE deja abiertas por milímetros

    def panos(
        self, caras_vigas: list[Segmento], columnas: list[Caja], excluir: list[Caja], lado_minimo: float
    ) -> list[list[Punto]]:
        """Los paños son los huecos que dejan vigas y columnas: se unen las caras de viga (con una
        tolerancia que cierra uniones abiertas) y las columnas, y cada hueco interior es un paño.
        Se descartan los huecos donde no cabe un círculo de diámetro `lado_minimo` (el interior de
        las vigas) y los que caen en zonas excluidas."""
        tol = self.TOLERANCIA_UNION
        partes = [
            LineString([(s.a.x, s.a.y), (s.b.x, s.b.y)]).buffer(tol, cap_style="square", join_style="mitre")
            for s in caras_vigas
            if s.longitud > 1e-6
        ]
        partes += [box(c.xmin, c.ymin, c.xmax, c.ymax) for c in columnas]
        if not partes:
            return []
        red = unary_union(partes)
        zonas = [box(c.xmin, c.ymin, c.xmax, c.ymax) for c in excluir]
        resultado: list[list[Punto]] = []
        for poligono in getattr(red, "geoms", [red]):
            for anillo in poligono.interiors:
                pano = Polygon(anillo).buffer(tol, join_style="mitre")
                if pano.is_empty or not isinstance(pano, Polygon):
                    continue
                if 2 * shapely.maximum_inscribed_circle(pano, 0.005).length < lado_minimo:
                    continue  # interior de viga o resto donde no cabe la placa
                if any(pano.intersection(z).area > 0.05 * pano.area for z in zonas):
                    continue
                resultado.append([Punto(x, y) for x, y in list(pano.exterior.coords)[:-1]])
        return resultado

    def recortar(self, pano: list[Punto], a: Punto, b: Punto) -> list[tuple[Punto, Punto]]:
        poli = Polygon([(p.x, p.y) for p in pano])
        inter = poli.intersection(LineString([(a.x, a.y), (b.x, b.y)]))
        partes = getattr(inter, "geoms", [inter])
        tramos = []
        for g in partes:
            if isinstance(g, LineString) and g.length > 1e-6:
                (x0, y0), (x1, y1) = g.coords[0], g.coords[-1]
                tramos.append((Punto(x0, y0), Punto(x1, y1)))
        return tramos

    def extension(self, pano: list[Punto], orientacion: Orientacion) -> tuple[float, float]:
        if orientacion is Orientacion.VERTICAL:
            return min(p.x for p in pano), max(p.x for p in pano)
        return min(p.y for p in pano), max(p.y for p in pano)

    def punto_interior(self, pano: list[Punto]) -> Punto:
        poli = Polygon([(p.x, p.y) for p in pano])
        centro = shapely.maximum_inscribed_circle(poli, 0.01).coords[0]
        return Punto(centro[0], centro[1])
