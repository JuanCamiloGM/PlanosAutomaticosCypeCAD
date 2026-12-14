from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaCuadroMemoria(IReglaVerificable):
    """MEM-01: el cuadro de especificaciones no tiene datos PENDIENTE (lo que falta en la memoria
    queda señalado para el usuario)."""

    id = "MEM-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        cuadros = [b for b in ctx.bloques_de(TipoBloque.CUADRO_ESPECIFICACIONES) if b.ids]
        if not cuadros:
            return ResultadoRegla.de(["No se dibujó el cuadro de especificaciones"], 1)
        textos = [e.texto_plano for b in cuadros for e in ctx.salida.entidades(ids=b.ids) if e.tipo.es_texto]
        pendientes = [t for t in textos if "PENDIENTE" in t.upper()]
        fallas = [f"{len(pendientes)} datos PENDIENTE en el cuadro de especificaciones"] if pendientes else []
        return ResultadoRegla.de(fallas, len(textos))
