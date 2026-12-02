from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.contratos.i_lector_memoria import ILectorMemoria
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.severidad import Severidad


class AgenteMemoria(AgenteBase):
    """Lee la memoria de cálculo del proyecto para el cuadro de especificaciones y la revisión."""

    nombre = "memoria"
    descripcion = "Lee los parámetros de diseño de la memoria de cálculo"

    def __init__(self, lector: ILectorMemoria) -> None:
        self._lector = lector

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        if not ctx.proyecto.memoria_pdf:
            res.agregar(Severidad.AVISO, "No hay memoria de cálculo en la carpeta: el cuadro queda pendiente")
            return False
        ctx.parametros_diseno = self._lector.leer(ctx.proyecto.memoria_pdf)
        p = ctx.parametros_diseno
        res.metricas["campos_leidos"] = len(p.valores)
        res.metricas["campos_faltantes"] = len(p.faltantes)
        res.agregar(Severidad.INFO, f"Memoria leída: {ctx.proyecto.memoria_pdf}")
        if p.faltantes:
            res.agregar(Severidad.AVISO, "Datos que no están en el texto de la memoria", ", ".join(p.faltantes))
        return True
