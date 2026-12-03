from abc import ABC, abstractmethod

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.caja import Caja


class IRenderizadorMarcos(ABC):
    """Dibuja zonas de un dibujo como imágenes PNG (solo lectura): para que el analista o el
    orquestador vean un marco de CYPE o una hoja terminada."""

    @abstractmethod
    def png(self, documento: IDocumentoDibujo, zona: Caja, ancho_px: int) -> bytes: ...

    def pngs(self, documento: IDocumentoDibujo, zonas: list[Caja], ancho_px: int) -> list[bytes]:
        """Varias zonas del mismo dibujo. Las implementaciones pueden dibujar una sola vez."""
        return [self.png(documento, z, ancho_px) for z in zonas]
