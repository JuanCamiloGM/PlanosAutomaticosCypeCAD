from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaSinVigasMetalicas(IReglaVerificable):
    """VIG-04: ningún despiece de vigas contiene vigas metálicas (capa de contorno de acero)."""

    id = "VIG-04"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        capa = ctx.configuracion.cype.capa_contorno_viga_acero
        bloques = [b for b in ctx.bloques_de(TipoBloque.DESPIECE_VIGA) if b.ids]
        fallas = [f"'{b.etiqueta}' tiene viga metálica" for b in bloques if ctx.salida.entidades(ids=b.ids, capas=[capa])]
        return ResultadoRegla.de(fallas, len(bloques))
