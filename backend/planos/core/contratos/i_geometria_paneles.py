from abc import ABC, abstractmethod

from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto
from planos.core.modelos.segmento import Segmento
from planos.core.tipos.orientacion import Orientacion


class IGeometriaPaneles(ABC):
    """Operaciones de polígonos para la placa aligerada (paños entre vigas y viguetas)."""

    @abstractmethod
    def panos(
        self, caras_vigas: list[Segmento], columnas: list[Caja], excluir: list[Caja], lado_minimo: float
    ) -> list[list[Punto]]:
        """Paños cerrados por vigas y columnas, sin franjas de viga ni zonas excluidas (escaleras)."""

    @abstractmethod
    def recortar(self, pano: list[Punto], a: Punto, b: Punto) -> list[tuple[Punto, Punto]]:
        """Partes de la recta a-b que quedan dentro del paño."""

    @abstractmethod
    def extension(self, pano: list[Punto], orientacion: Orientacion) -> tuple[float, float]:
        """Rango (min, max) del paño en la dirección perpendicular a las viguetas."""

    @abstractmethod
    def punto_interior(self, pano: list[Punto]) -> Punto:
        """Un punto dentro del paño, lejos de los bordes (para escribir su número)."""
