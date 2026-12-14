from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class RectangulosZapata:
    """Lee de la planta de cimentación los contornos completos de zapata (capa ZAPATAS)."""

    CAPA = "ZAPATAS"

    def contornos(self, ctx: ContextoEjecucion) -> list[EntidadDibujo]:
        ids = [i for b in ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION) for i in b.ids]
        return [e for e in ctx.salida.entidades(ids=ids, capas=[self.CAPA]) if e.tipo is TipoEntidad.POLILINEA]

    @staticmethod
    def es_rectangulo(e: EntidadDibujo, tol: float = 0.002) -> bool:
        if not e.cerrada or e.caja is None or not 4 <= len(e.puntos) <= 5:
            return False
        c: Caja = e.caja
        return all(
            (abs(p.x - c.xmin) < tol or abs(p.x - c.xmax) < tol) and (abs(p.y - c.ymin) < tol or abs(p.y - c.ymax) < tol)
            for p in e.puntos
        )

    def entidades_planta(self, ctx: ContextoEjecucion) -> list[EntidadDibujo]:
        ids = [i for b in ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION) for i in b.ids]
        return ctx.salida.entidades(ids=ids)
