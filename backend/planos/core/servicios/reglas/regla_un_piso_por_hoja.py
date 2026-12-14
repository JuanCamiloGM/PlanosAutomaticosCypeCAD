from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaUnPisoPorHoja(IReglaVerificable):
    """VIG-01: cada hoja de despieces de vigas tiene vigas de un solo piso."""

    id = "VIG-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for hoja in ctx.hojas:
            pisos = {b.piso for b in ctx.bloques_de(TipoBloque.DESPIECE_VIGA) if b.hoja == hoja.indice - 1}
            if not pisos:
                continue
            revisados += 1
            if len(pisos) > 1:
                fallas.append(f"{hoja.nombre}: vigas de los pisos {sorted(p for p in pisos if p is not None)}")
        return ResultadoRegla.de(fallas, revisados)
