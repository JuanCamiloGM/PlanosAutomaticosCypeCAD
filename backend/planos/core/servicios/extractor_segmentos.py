from __future__ import annotations

from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.segmento import Segmento
from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.tipo_entidad import TipoEntidad


class ExtractorSegmentos:
    """Descompone líneas y polilíneas en segmentos rectos (con el id de su entidad)."""

    def extraer(
        self, entidades: list[EntidadDibujo], transformacion: Transformacion | None = None
    ) -> list[Segmento]:
        t = transformacion or Transformacion.identidad()
        segmentos: list[Segmento] = []
        for e in entidades:
            if e.tipo not in (TipoEntidad.LINEA, TipoEntidad.POLILINEA) or len(e.puntos) < 2:
                continue
            pts = [t.aplicar(p) for p in e.puntos]
            if e.cerrada:
                pts.append(pts[0])
            for a, b in zip(pts, pts[1:]):
                if a.distancia(b) > 1e-9:
                    segmentos.append(Segmento(a, b, e.id))
        return segmentos
