from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.grupo_etiquetado import GrupoEtiquetado
from planos.core.modelos.punto import Punto


class AsignadorCotas:
    """Asigna cada cota al dibujo que mide: sus dos puntos de definición están sobre él. Es exacto,
    a diferencia de la cercanía a la etiqueta (la cota puede quedar más cerca de la vecina)."""

    TOL_PROLONGACION = 0.10

    def asignar(self, grupos: list[GrupoEtiquetado], cotas: list[EntidadDibujo], entidades: list[EntidadDibujo]) -> list[str]:
        """Agrega cada cota a su grupo. Devuelve las que no miden ninguno."""
        por_id = {e.id: e.caja for e in entidades if e.caja is not None}
        cajas = [(g, [por_id[i] for i in g.ids if i in por_id]) for g in grupos]
        sin_dueno = []
        for c in cotas:
            medidos = c.puntos[1:3]
            opciones = [(sum(min(self._distancia(p, k) for k in ks) for p in medidos), g) for g, ks in cajas if ks]
            if len(medidos) < 2 or not opciones:
                sin_dueno.append(c.id)
                continue
            dueno = min(opciones, key=lambda o: o[0])[1]
            dueno.ids.append(c.id)
            if c.caja is not None:
                dueno.caja = c.caja if dueno.caja is None else Caja.union([dueno.caja, c.caja])
        return sin_dueno

    def asignar_prolongaciones(
        self, grupos: list[GrupoEtiquetado], lineas: list[EntidadDibujo], cotas: list[EntidadDibujo]
    ) -> list[str]:
        """CYPE dibuja sueltas las líneas que van de la pieza a la cota: cada una sigue a su cota.
        Devuelve las que no son de ninguna."""
        dueno = {i: g for g in grupos for i in g.ids}
        con_dueno = [c for c in cotas if c.id in dueno]
        sin_dueno = []
        for linea in lineas:
            cota = min(con_dueno, key=lambda c: self.distancia_prolongacion(linea, c), default=None)
            if cota is None or self.distancia_prolongacion(linea, cota) > self.TOL_PROLONGACION:
                sin_dueno.append(linea.id)
                continue
            grupo = dueno[cota.id]
            grupo.ids.append(linea.id)
            grupo.caja = linea.caja if grupo.caja is None else Caja.union([grupo.caja, linea.caja])
        return sin_dueno

    @staticmethod
    def distancia_prolongacion(linea: EntidadDibujo, cota: EntidadDibujo) -> float:
        """Qué tan lejos está la línea del tramo que une un punto medido con la línea de cota."""
        if len(cota.puntos) < 3 or linea.caja is None:
            return float("inf")
        c, base = linea.caja, cota.puntos[0]
        distancias = []
        for p in cota.puntos[1:3]:
            if c.ancho < c.alto:  # línea vertical: prolonga el punto hacia arriba o hacia abajo
                tramo = Caja(p.x, min(p.y, base.y), p.x, max(p.y, base.y))
            else:
                tramo = Caja(min(p.x, base.x), p.y, max(p.x, base.x), p.y)
            distancias.append(max(tramo.xmin - c.xmax, 0.0, c.xmin - tramo.xmax) + max(tramo.ymin - c.ymax, 0.0, c.ymin - tramo.ymax))
        return min(distancias)

    @staticmethod
    def _distancia(p: Punto, c: Caja) -> float:
        dx = max(c.xmin - p.x, 0.0, p.x - c.xmax)
        dy = max(c.ymin - p.y, 0.0, p.y - c.ymax)
        return (dx * dx + dy * dy) ** 0.5
