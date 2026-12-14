from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.rectangulos_zapata import RectangulosZapata


class ReglaContornoZapatas(IReglaVerificable):
    """CIM-01: cada zapata reconocida tiene su contorno completo y rectangular en la planta."""

    id = "CIM-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = RectangulosZapata()
        contornos = lector.contornos(ctx)
        fallas = [f"Contorno de zapata no rectangular o abierto (entidad {e.id})" for e in contornos if not lector.es_rectangulo(e)]
        if ctx.zapatas and len(contornos) != len(ctx.zapatas):
            fallas.append(f"Hay {len(ctx.zapatas)} zapatas y {len(contornos)} contornos completos")
        return ResultadoRegla.de(fallas, max(len(contornos), len(ctx.zapatas)))
