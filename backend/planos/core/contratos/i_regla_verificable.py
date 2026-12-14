from __future__ import annotations

from abc import ABC, abstractmethod

from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class IReglaVerificable(ABC):
    """Verificación automática de una regla del catálogo, medida sobre el plano generado.

    Debe ser independiente de los agentes: mira el dibujo, no lo que el agente dice que hizo.
    """

    @property
    @abstractmethod
    def id(self) -> str: ...

    @abstractmethod
    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla: ...
