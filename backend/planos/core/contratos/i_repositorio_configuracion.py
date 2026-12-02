from abc import ABC, abstractmethod

from planos.core.modelos.configuracion import Configuracion


class IRepositorioConfiguracion(ABC):
    """Carga el estándar de capas, estilos, hoja y rótulo."""

    @abstractmethod
    def cargar(self) -> Configuracion: ...
