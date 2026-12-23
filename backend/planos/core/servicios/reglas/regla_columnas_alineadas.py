from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaColumnasAlineadas(IReglaVerificable):
    """COL-03: las columnas de una fila arrancan a la misma altura, como en las entregas."""

    id = "COL-03"
    TOL = 0.02

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        bloques = [b for b in ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA) if b.ids and b.hoja is not None]
        fallas = []
        for i, a in enumerate(bloques):
            for b in bloques[i + 1:]:
                misma_fila = a.hoja == b.hoja and min(a.caja.ymax, b.caja.ymax) > max(a.caja.ymin, b.caja.ymin)
                if misma_fila and abs((a.caja.ymax - a.ancla) - (b.caja.ymax - b.ancla)) > self.TOL:
                    fallas.append(f"{ctx.hojas[a.hoja].nombre}: {a.etiqueta} y {b.etiqueta} no arrancan a la misma altura")
        return ResultadoRegla.de(fallas, len(bloques))
