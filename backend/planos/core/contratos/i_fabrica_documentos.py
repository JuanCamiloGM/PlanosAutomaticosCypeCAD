from abc import ABC, abstractmethod

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo


class IFabricaDocumentos(ABC):
    """Abre documentos existentes (solo lectura) o crea el documento de salida."""

    @abstractmethod
    def abrir(self, ruta_dxf: str, nombre: str) -> IDocumentoDibujo: ...

    @abstractmethod
    def nuevo(self, nombre: str) -> IDocumentoDibujo: ...
