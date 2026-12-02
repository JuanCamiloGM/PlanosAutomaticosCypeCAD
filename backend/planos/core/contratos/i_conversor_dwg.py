from abc import ABC, abstractmethod


class IConversorDwg(ABC):
    """Convierte entre DWG y DXF. Nunca escribe sobre el archivo de origen."""

    @abstractmethod
    def dwg_a_dxf(self, ruta_dwg: str, ruta_dxf: str) -> None: ...

    @abstractmethod
    def dxf_a_dwg(self, ruta_dxf: str, ruta_dwg: str) -> None: ...
