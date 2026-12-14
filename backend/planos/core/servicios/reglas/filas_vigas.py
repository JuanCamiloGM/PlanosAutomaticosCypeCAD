from __future__ import annotations

from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.tipos.tipo_bloque import TipoBloque


class FilasVigas:
    """Agrupa los despieces de vigas por hoja y fila (filas por el eje de la viga), con la caja
    leída del dibujo, en orden de lectura."""

    TOLERANCIA = 0.05

    def filas(self, ctx: ContextoEjecucion) -> list[list[tuple[Bloque, Caja, float]]]:
        """Cada elemento: (bloque, caja actual, altura del eje de su viga)."""
        piezas = []
        for b in ctx.bloques_de(TipoBloque.DESPIECE_VIGA):
            if b.hoja is None or not b.ids:
                continue
            caja = ctx.salida.caja_de(b.ids)
            piezas.append((b, caja, caja.ymax - b.ancla))
        piezas.sort(key=lambda p: (p[0].hoja, -p[2], p[1].xmin))
        filas: list[list[tuple[Bloque, Caja, float]]] = []
        for p in piezas:
            if filas and filas[-1][0][0].hoja == p[0].hoja and abs(filas[-1][0][2] - p[2]) <= self.TOLERANCIA:
                filas[-1].append(p)
            else:
                filas.append([p])
        return [sorted(f, key=lambda p: p[1].xmin) for f in filas]
