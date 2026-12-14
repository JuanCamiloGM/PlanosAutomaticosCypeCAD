from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.verificador_integridad import VerificadorIntegridad


class ReglaCapasPorAgente(IReglaVerificable):
    """INT-02: lo que dibuja cada agente está en una capa del estándar que ese agente tiene permitida."""

    id = "INT-02"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        informe = VerificadorIntegridad(capas_elasticas=ctx.configuracion.cype.capas_elasticas).verificar(
            ctx.salida, ctx.documentos_fuente, ctx.configuracion.capas
        )
        fallas = [d for d in informe.diferencias if d.startswith("Agente")]
        return ResultadoRegla.de(fallas, max(1, informe.entidades_agentes_verificadas))
