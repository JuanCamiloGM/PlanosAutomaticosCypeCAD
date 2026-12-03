from __future__ import annotations

import io

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from ezdxf.addons.drawing import Frontend, RenderContext  # noqa: E402
from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration  # noqa: E402
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend  # noqa: E402

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo  # noqa: E402
from planos.core.contratos.i_renderizador_marcos import IRenderizadorMarcos  # noqa: E402
from planos.core.modelos.caja import Caja  # noqa: E402


class RenderizadorMarcosMatplotlib(IRenderizadorMarcos):
    """Imagen en blanco y negro de una zona del dibujo (solo lectura)."""

    def png(self, documento: IDocumentoDibujo, zona: Caja, ancho_px: int) -> bytes:
        doc = documento.drawing  # type: ignore[attr-defined]
        proporcion = zona.alto / zona.ancho if zona.ancho > 0 else 1.0
        dpi = 100
        fig = plt.figure(figsize=(ancho_px / dpi, max(2.0, ancho_px * proporcion / dpi)), dpi=dpi)
        try:
            ax = fig.add_axes([0, 0, 1, 1])
            config = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK)
            Frontend(RenderContext(doc), MatplotlibBackend(ax), config=config).draw_layout(doc.modelspace(), finalize=False)
            ax.set_xlim(zona.xmin, zona.xmax)
            ax.set_ylim(zona.ymin, zona.ymax)
            ax.set_aspect("equal")
            ax.axis("off")
            salida = io.BytesIO()
            fig.savefig(salida, format="png", facecolor="white")
            return salida.getvalue()
        finally:
            plt.close(fig)
