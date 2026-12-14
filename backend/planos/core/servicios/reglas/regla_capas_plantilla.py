from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaCapasPlantilla(IReglaVerificable):
    """CAP-01: las capas que existen en la plantilla del usuario tienen su color, tipo y grosor de línea."""

    id = "CAP-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        plantilla = ctx.configuracion.capas_plantilla
        actuales = ctx.salida.propiedades_capas()
        comunes = [n for n in actuales if n in plantilla]
        fallas = []
        for n in comunes:
            a, p = actuales[n], plantilla[n]
            grosor_a = round(a.grosor_mm, 2) if a.grosor_mm is not None else None
            grosor_p = round(p.grosor_mm, 2) if p.grosor_mm is not None else None
            if (a.color, a.tipo_linea.upper(), grosor_a) != (p.color, p.tipo_linea.upper(), grosor_p):
                fallas.append(f"{n}: color {a.color}/{p.color}, línea {a.tipo_linea}/{p.tipo_linea}, grosor {grosor_a}/{grosor_p} (plano/plantilla)")
        return ResultadoRegla.de(fallas, len(comunes))
