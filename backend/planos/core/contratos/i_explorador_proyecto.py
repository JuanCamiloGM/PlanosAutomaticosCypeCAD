from abc import ABC, abstractmethod

from planos.core.modelos.proyecto_localizado import ProyectoLocalizado


class IExploradorProyecto(ABC):
    """Localiza los insumos dentro de la carpeta de un proyecto (sin modificar nada)."""

    @abstractmethod
    def explorar(self, carpeta: str) -> ProyectoLocalizado: ...
