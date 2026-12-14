from __future__ import annotations

from ezdxf import bbox
from ezdxf.entities import DXFGraphic

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.tipos.tipo_entidad import TipoEntidad


class ConvertidorEntidadEzdxf:
    """Traduce una entidad de ezdxf a la vista de dominio EntidadDibujo.

    Los 'puntos' son los que definen la entidad (sirven para verificar la integridad):
    extremos de líneas, vértices de polilíneas, centro de círculos/arcos y extremos del arco,
    punto de inserción de textos y puntos de definición de cotas.
    """

    _TIPOS = {
        "LINE": TipoEntidad.LINEA,
        "LWPOLYLINE": TipoEntidad.POLILINEA,
        "POLYLINE": TipoEntidad.POLILINEA,
        "CIRCLE": TipoEntidad.CIRCULO,
        "ARC": TipoEntidad.ARCO,
        "TEXT": TipoEntidad.TEXTO,
        "MTEXT": TipoEntidad.MTEXTO,
        "DIMENSION": TipoEntidad.COTA,
        "HATCH": TipoEntidad.ACHURADO,
        "INSERT": TipoEntidad.BLOQUE,
    }

    def convertir(self, e: DXFGraphic, con_caja: bool = True) -> EntidadDibujo:
        tipo_dxf = e.dxftype()
        tipo = self._TIPOS.get(tipo_dxf, TipoEntidad.OTRO)
        texto: str | None = None
        altura: float | None = None
        radio: float | None = None
        cerrada = False
        estilo: str | None = None
        fondo = False
        rotacion = 0.0
        if tipo_dxf == "LINE":
            puntos = [self._p(e.dxf.start), self._p(e.dxf.end)]
        elif tipo_dxf == "LWPOLYLINE":
            ocs = e.ocs()
            puntos = [self._p(ocs.to_wcs((x, y, e.dxf.elevation))) for x, y in e.get_points("xy")]
            cerrada = bool(e.closed)
        elif tipo_dxf == "POLYLINE":
            ocs = e.ocs() if e.is_2d_polyline else None
            puntos = [self._p(ocs.to_wcs(v.dxf.location) if ocs else v.dxf.location) for v in e.vertices]
            cerrada = bool(e.is_closed)
        elif tipo_dxf == "CIRCLE":
            puntos = [self._p(e.ocs().to_wcs(e.dxf.center))]
            radio = float(e.dxf.radius)
        elif tipo_dxf == "ARC":
            puntos = [self._p(e.ocs().to_wcs(e.dxf.center)), self._p(e.start_point), self._p(e.end_point)]
            radio = float(e.dxf.radius)
        elif tipo_dxf == "TEXT":
            puntos = [self._p(e.dxf.insert)]
            texto, altura = e.dxf.text, float(e.dxf.height)
            estilo, rotacion = e.dxf.get("style", "Standard"), float(e.dxf.get("rotation", 0.0))
        elif tipo_dxf == "MTEXT":
            puntos = [self._p(e.dxf.insert)]
            texto, altura = e.text, float(e.dxf.char_height)
            estilo, rotacion = e.dxf.get("style", "Standard"), float(e.get_rotation())
            fondo = bool(e.dxf.get("bg_fill", 0))
        elif tipo_dxf == "DIMENSION":
            puntos = [self._p(e.dxf.defpoint)]
            for k in ("defpoint2", "defpoint3", "defpoint4", "defpoint5"):
                if e.dxf.hasattr(k):
                    puntos.append(self._p(e.dxf.get(k)))
            texto = e.dxf.get("text", "")
            estilo, rotacion = e.dxf.get("dimstyle", "Standard"), float(e.dxf.get("angle", 0.0))
        elif tipo_dxf == "HATCH":
            puntos = self._puntos_achurado(e)
            texto = f"{e.dxf.pattern_name}@{round(float(e.dxf.pattern_scale), 6)}"
        elif tipo_dxf == "INSERT":
            puntos = [self._p(e.dxf.insert)]
            texto = e.dxf.name
        elif e.dxf.hasattr("vtx0"):
            puntos = [self._p(e.dxf.get(f"vtx{i}")) for i in range(4) if e.dxf.hasattr(f"vtx{i}")]
        else:
            puntos = []
        caja = self._caja(e, puntos) if con_caja else None
        return EntidadDibujo(
            id=e.dxf.handle,
            tipo=tipo,
            capa=e.dxf.layer,
            puntos=tuple(puntos),
            caja=caja,
            texto=texto,
            altura=altura,
            radio=radio,
            cerrada=cerrada,
            estilo=estilo,
            color=int(e.dxf.get("color", 256)),
            fondo=fondo,
            rotacion=rotacion,
        )

    @staticmethod
    def _p(v) -> Punto:
        return Punto(float(v[0]), float(v[1]))

    def _puntos_achurado(self, e) -> list[Punto]:
        puntos: list[Punto] = []
        for camino in e.paths:
            if hasattr(camino, "vertices"):
                puntos += [Punto(float(v[0]), float(v[1])) for v in camino.vertices]
            else:
                for borde in camino.edges:
                    if hasattr(borde, "start"):
                        puntos.append(self._p(borde.start))
                    elif hasattr(borde, "center"):
                        puntos.append(self._p(borde.center))
        return puntos

    @staticmethod
    def _caja(e: DXFGraphic, puntos: list[Punto]) -> Caja | None:
        try:
            ext = bbox.extents([e], fast=True)
            if ext.has_data:
                return Caja(ext.extmin.x, ext.extmin.y, ext.extmax.x, ext.extmax.y)
        except Exception:  # noqa: BLE001 - entidades raras: se usa la caja de sus puntos
            pass
        return Caja.de_puntos(puntos) if puntos else None
