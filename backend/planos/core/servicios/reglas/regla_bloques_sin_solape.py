from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaBloquesSinSolape(IReglaVerificable):
    """HOJ-02: ningún bloque (planta, despiece, cuadro) se monta sobre otro en la misma hoja."""

    id = "HOJ-02"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for hoja in ctx.hojas:
            bloques = [(b, ctx.salida.caja_de(b.ids)) for b in ctx.bloques if b.hoja == hoja.indice - 1 and b.ids]
            revisados += len(bloques)
            for i, (a, ca) in enumerate(bloques):
                for b, cb in bloques[i + 1:]:
                    if ca and cb and ca.se_solapa(cb, -0.01):
                        fallas.append(f"{hoja.nombre}: '{a.etiqueta}' se monta sobre '{b.etiqueta}'")
        return ResultadoRegla.de(fallas, revisados)
