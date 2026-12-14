from __future__ import annotations

import re

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaCodigoRotulo(IReglaVerificable):
    """ROT-01: cada rótulo tiene el código de ESTE proyecto y ningún código de otro."""

    id = "ROT-01"
    CAPA = "ROTULO"
    PATRON = re.compile(r"EST-\d{3,5}")

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas = []
        for hoja in ctx.hojas:
            textos = " ".join(e.texto_plano for e in ctx.salida.entidades(capas=[self.CAPA], caja=hoja.caja_papel) if e.tipo.es_texto)
            if ctx.datos.codigo_rotulo not in textos:
                fallas.append(f"{hoja.nombre}: el rótulo no tiene {ctx.datos.codigo_rotulo}")
            otros = sorted({c for c in self.PATRON.findall(textos) if c != ctx.datos.codigo})
            if otros:
                fallas.append(f"{hoja.nombre}: el rótulo tiene códigos de otro proyecto {otros}")
        return ResultadoRegla.de(fallas, len(ctx.hojas))
