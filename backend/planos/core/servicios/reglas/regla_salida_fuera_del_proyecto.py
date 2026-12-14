from __future__ import annotations

import os

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaSalidaFueraDelProyecto(IReglaVerificable):
    """INT-03: la salida no cae dentro de la carpeta del proyecto, salvo en su subcarpeta de salida."""

    id = "INT-03"

    def __init__(self, subcarpeta_salida: str) -> None:
        self._sub = subcarpeta_salida.lower()

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        salida = os.path.normcase(os.path.abspath(ctx.carpeta_salida))
        proyecto = os.path.normcase(os.path.abspath(ctx.proyecto.carpeta))
        fallas = []
        if salida == proyecto or salida.startswith(proyecto + os.sep):
            partes = os.path.relpath(salida, proyecto).lower().split(os.sep)
            if self._sub not in partes:
                fallas.append(f"La salida está dentro del proyecto fuera de {self._sub.upper()}: {ctx.carpeta_salida}")
        return ResultadoRegla.de(fallas, 1)
