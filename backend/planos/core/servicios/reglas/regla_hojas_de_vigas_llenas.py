from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.filas_vigas import FilasVigas


class ReglaHojasDeVigasLlenas(IReglaVerificable):
    """VIG-01: las vigas siguen de corrido por piso y número; una hoja no termina dejando un espacio
    donde cabía la primera fila de la hoja siguiente."""

    id = "VIG-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        por_hoja: dict[int, list] = {}
        for fila in FilasVigas().filas(ctx):
            por_hoja.setdefault(fila[0][0].hoja, []).append((max(c.ymax for _, c, _ in fila), min(c.ymin for _, c, _ in fila)))
        fallas = []
        sep = ctx.configuracion.hoja.separacion_vigas
        for hoja, siguiente in zip(sorted(por_hoja), sorted(por_hoja)[1:]):
            libre = min(f[1] for f in por_hoja[hoja]) - ctx.hojas[hoja].caja_util.ymin
            techo, piso = por_hoja[siguiente][0]
            if libre >= techo - piso + sep + 0.01:
                fallas.append(f"{ctx.hojas[hoja].nombre}: quedan {libre:.1f} m libres y cabía la primera fila de {ctx.hojas[siguiente].nombre}")
        return ResultadoRegla.de(fallas, len(por_hoja))
