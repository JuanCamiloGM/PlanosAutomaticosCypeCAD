import ezdxf

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.contratos.i_fabrica_documentos import IFabricaDocumentos
from planos.infraestructura.dibujo.documento_ezdxf import DocumentoEzdxf


class FabricaDocumentosEzdxf(IFabricaDocumentos):
    """Abre copias DXF de los DWG de CYPE (solo lectura) y crea el dibujo de salida."""

    def abrir(self, ruta_dxf: str, nombre: str) -> IDocumentoDibujo:
        return DocumentoEzdxf(ezdxf.readfile(ruta_dxf), nombre, solo_lectura=True)

    def nuevo(self, nombre: str) -> IDocumentoDibujo:
        return DocumentoEzdxf(DocumentoEzdxf.nuevo_drawing(), nombre, solo_lectura=False)
