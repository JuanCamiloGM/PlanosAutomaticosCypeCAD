from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaDentroDelArea(IReglaVerificable):
    """HOJ-01: cada bloque queda dentro del área útil de su hoja (sin tocar el rótulo) y no queda
    nada dibujado fuera de las hojas."""

    id = "HOJ-01"
    TOLERANCIA = 0.02

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for b in ctx.bloques:
            if not b.ids or b.hoja is None:
                continue
            revisados += 1
            caja = ctx.salida.caja_de(b.ids)
            util = ctx.hojas[b.hoja].caja_util
            if caja is not None and not util.contiene(caja, self.TOLERANCIA):
                fallas.append(f"{ctx.hojas[b.hoja].nombre}: '{b.etiqueta}' se sale del área útil")
        fuera = [
            e for e in ctx.salida.entidades()
            if e.caja is not None and not any(h.caja_papel.contiene_punto(e.caja.centro, 0.01) for h in ctx.hojas)
        ]
        if fuera:
            fallas.append(f"{len(fuera)} entidades fuera de las hojas (capas: {sorted({e.capa for e in fuera})[:8]})")
        return ResultadoRegla.de(fallas, revisados)
