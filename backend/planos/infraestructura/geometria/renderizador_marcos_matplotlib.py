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
from planos.core.modelos.punto import Punto  # noqa: E402


class RenderizadorMarcosMatplotlib(IRenderizadorMarcos):
    """Imagen en blanco y negro de zonas del dibujo (solo lectura)."""

    DPI = 100

    def png(self, documento: IDocumentoDibujo, zona: Caja, ancho_px: int) -> bytes:
        return self.pngs(documento, [zona], ancho_px)[0]

    def png_con_marcas(
        self, documento: IDocumentoDibujo, zona: Caja, ancho_px: int, marcas: list[tuple[Punto, str]]
    ) -> bytes:
        return self.pngs(documento, [zona], ancho_px, marcas)[0]

    def pngs(
        self, documento: IDocumentoDibujo, zonas: list[Caja], ancho_px: int, marcas: list[tuple[Punto, str]] | None = None
    ) -> list[bytes]:
        """Dibuja una sola vez lo que toca alguna zona (no el dibujo completo) y recorta cada una."""
        if not zonas:
            return []
        doc = documento.drawing  # type: ignore[attr-defined]
        visibles = {
            e.id for e in documento.entidades() if e.caja is None or any(e.caja.se_solapa(z, 0.01) for z in zonas)
        }
        fig = plt.figure(figsize=self._tamano(zonas[0], ancho_px), dpi=self.DPI)
        # En blanco y negro el fondo enmascarado taparía el texto: se quita solo mientras se dibuja.
        enmascarados = [(m, m.dxf.bg_fill) for m in doc.modelspace().query("MTEXT") if m.dxf.get("bg_fill", 0)]
        for m, _ in enmascarados:
            m.dxf.bg_fill = 0
        try:
            ax = fig.add_axes([0, 0, 1, 1])
            config = Configuration(background_policy=BackgroundPolicy.WHITE, color_policy=ColorPolicy.BLACK)
            Frontend(RenderContext(doc), MatplotlibBackend(ax), config=config).draw_layout(
                doc.modelspace(), finalize=False, filter_func=lambda e: e.dxf.handle in visibles
            )
            ax.set_aspect("equal")
            ax.axis("off")
            for punto, texto in marcas or []:
                ax.text(punto.x, punto.y, texto, color="red", fontsize=14, fontweight="bold", ha="center", va="center",
                        bbox={"boxstyle": "circle", "facecolor": "white", "edgecolor": "red"})
            imagenes = []
            for zona in zonas:
                fig.set_size_inches(*self._tamano(zona, ancho_px))
                ax.set_xlim(zona.xmin, zona.xmax)
                ax.set_ylim(zona.ymin, zona.ymax)
                salida = io.BytesIO()
                fig.savefig(salida, format="png", facecolor="white")
                imagenes.append(salida.getvalue())
            return imagenes
        finally:
            for m, valor in enmascarados:
                m.dxf.bg_fill = valor
            plt.close(fig)

    def _tamano(self, zona: Caja, ancho_px: int) -> tuple[float, float]:
        proporcion = zona.alto / zona.ancho if zona.ancho > 0 else 1.0
        return ancho_px / self.DPI, max(2.0, ancho_px * proporcion / self.DPI)
