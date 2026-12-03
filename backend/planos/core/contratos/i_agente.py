from abc import ABC, abstractmethod

from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente


class IAgente(ABC):
    """Un agente hace una sola tarea, solo escribe en sus capas y nunca altera datos de CYPE.

    Si le falta un insumo no detiene la corrida: deja un aviso y termina como OMITIDO.
    """

    @property
    @abstractmethod
    def nombre(self) -> str: ...

    @property
    @abstractmethod
    def descripcion(self) -> str: ...

    @property
    def requiere(self) -> tuple[str, ...]:
        """Agentes de los que depende. Si alguno fue revertido, este no se ejecuta."""
        return ()

    @abstractmethod
    def ejecutar(self, contexto: ContextoEjecucion) -> ResultadoAgente: ...
