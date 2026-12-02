from abc import ABC, abstractmethod

from planos.core.modelos.parametros_diseno import ParametrosDiseno


class ILectorMemoria(ABC):
    """Extrae los parámetros de diseño de la memoria de cálculo."""

    @abstractmethod
    def leer(self, ruta_pdf: str) -> ParametrosDiseno: ...
