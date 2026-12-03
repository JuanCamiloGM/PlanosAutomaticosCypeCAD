from abc import ABC, abstractmethod

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.caja import Caja


class IRenderizadorMarcos(ABC):
    """Dibuja una zona de un DWG como imagen PNG (para que el analista la vea)."""

    @abstractmethod
    def png(self, documento: IDocumentoDibujo, zona: Caja, ancho_px: int) -> bytes: ...
