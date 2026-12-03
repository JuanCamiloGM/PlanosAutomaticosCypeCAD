from abc import ABC, abstractmethod

from planos.core.modelos.dictamen_analista import DictamenAnalista
from planos.core.modelos.expediente_proyecto import ExpedienteProyecto


class IAnalistaProyecto(ABC):
    """Analiza un proyecto antes de generar y recomienda qué responder en cada decisión.

    Nunca dibuja ni modifica datos de CYPE: solo elige entre las opciones que se le dan y
    explica por qué. El usuario confirma; los agentes y el verificador hacen el resto.
    """

    @property
    def necesita_imagenes(self) -> bool:
        """Si mira las plantas como imágenes (dibujarlas toma tiempo)."""
        return True

    @abstractmethod
    def analizar(self, expediente: ExpedienteProyecto) -> DictamenAnalista: ...
