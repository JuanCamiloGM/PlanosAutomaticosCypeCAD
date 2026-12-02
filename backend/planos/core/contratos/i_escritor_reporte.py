from abc import ABC, abstractmethod

from planos.core.modelos.reporte_final import ReporteFinal


class IEscritorReporte(ABC):
    """Escribe el reporte final en uno o varios formatos. Devuelve las rutas escritas."""

    @abstractmethod
    def escribir(self, reporte: ReporteFinal, carpeta: str) -> list[str]: ...
