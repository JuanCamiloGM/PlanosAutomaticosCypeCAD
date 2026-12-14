from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.verificador_integridad import VerificadorIntegridad


class ReglaIntegridad(IReglaVerificable):
    """INT-01: cada entidad de CYPE igual a su original (rígida o línea de referencia estirada)."""

    id = "INT-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        informe = VerificadorIntegridad(capas_elasticas=ctx.configuracion.cype.capas_elasticas).verificar(
            ctx.salida, ctx.documentos_fuente, ctx.configuracion.capas
        )
        fallas = [d for d in informe.diferencias if not d.startswith("Agente")]
        return ResultadoRegla.de(fallas, max(1, informe.entidades_cype_verificadas))
