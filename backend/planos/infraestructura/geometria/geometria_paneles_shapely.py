from __future__ import annotations

from shapely.geometry import LineString, Polygon, box
from shapely.ops import polygonize, unary_union

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto
from planos.core.modelos.segmento import Segmento
from planos.core.tipos.orientacion import Orientacion


class GeometriaPanelesShapely(IGeometriaPaneles):
    """Implementación con shapely."""

    def panos(
        self, caras_vigas: list[Segmento], columnas: list[Caja], excluir: list[Caja], lado_minimo: float
    ) -> list[list[Punto]]:
        lineas = [LineString([(s.a.x, s.a.y), (s.b.x, s.b.y)]) for s in caras_vigas if s.longitud > 1e-6]
        for c in columnas:
            lineas.append(box(c.xmin, c.ymin, c.xmax, c.ymax).exterior)
        if not lineas:
            return []
        red = unary_union(lineas)
        caras = list(polygonize(red))
        zonas = [box(c.xmin, c.ymin, c.xmax, c.ymax) for c in excluir]
        resultado: list[list[Punto]] = []
        for cara in caras:
            if not cara.is_valid or cara.area <= 0:
                continue
            rect = cara.minimum_rotated_rectangle
            xs, ys = rect.exterior.coords.xy
            lados = sorted(
                ((xs[i + 1] - xs[i]) ** 2 + (ys[i + 1] - ys[i]) ** 2) ** 0.5 for i in range(4)
            )
            if lados[0] < lado_minimo:
                continue  # franja de viga o resto pequeño
            if any(cara.intersection(z).area > 0.05 * cara.area for z in zonas):
                continue
            resultado.append([Punto(x, y) for x, y in list(cara.exterior.coords)[:-1]])
        resultado.sort(key=lambda p: (-max(q.y for q in p), min(q.x for q in p)))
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
