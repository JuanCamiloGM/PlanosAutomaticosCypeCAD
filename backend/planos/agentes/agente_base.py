from __future__ import annotations

import time
import traceback
from abc import abstractmethod

from planos.core.contratos.i_agente import IAgente
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.estado_agente import EstadoAgente
from planos.core.tipos.severidad import Severidad


class AgenteBase(IAgente):
    """Plantilla común: mide el tiempo, nunca deja caer la corrida y fija el estado final.

    Las subclases implementan _trabajar(). Si devuelven False, el agente queda OMITIDO
    (le faltó un insumo) y la corrida sigue.
    """

    def ejecutar(self, contexto: ContextoEjecucion) -> ResultadoAgente:
        resultado = ResultadoAgente(self.nombre, self.descripcion, EstadoAgente.EJECUTANDO)
        inicio = time.perf_counter()
        try:
            hizo_trabajo = self._trabajar(contexto, resultado)
            resultado.estado = resultado.estado_final() if hizo_trabajo is not False else EstadoAgente.OMITIDO
        except Exception as ex:  # noqa: BLE001 - un agente nunca detiene la corrida
            resultado.agregar(Severidad.CRITICO, f"Falla inesperada: {ex}", traceback.format_exc(limit=6))
            resultado.estado = EstadoAgente.ERROR
        resultado.duracion_s = round(time.perf_counter() - inicio, 2)
        return resultado

    @abstractmethod
    def _trabajar(self, contexto: ContextoEjecucion, resultado: ResultadoAgente) -> bool | None:
        """Hace la tarea. Devuelve False si se omitió por falta de insumos."""

    @staticmethod
    def _preparar_capas(contexto: ContextoEjecucion, *nombres: str) -> None:
        for nombre in nombres:
            contexto.salida.asegurar_capa(contexto.configuracion.capa(nombre))
