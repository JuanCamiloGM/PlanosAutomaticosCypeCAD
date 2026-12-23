from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.grupo_etiquetado import GrupoEtiquetado
from planos.core.modelos.punto import Punto


class AsignadorCotas:
    """Asigna cada cota al dibujo que mide: sus dos puntos de definición están sobre él. Es exacto,
    a diferencia de la cercanía a la etiqueta (la cota puede quedar más cerca de la vecina)."""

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

    @staticmethod
    def _distancia(p: Punto, c: Caja) -> float:
        dx = max(c.xmin - p.x, 0.0, p.x - c.xmax)
        dy = max(c.ymin - p.y, 0.0, p.y - c.ymax)
        return (dx * dx + dy * dy) ** 0.5
