import os

import pytest

from planos.casos_uso.renderizar_hojas import RenderizarHojas
from planos.core.contratos.i_conversor_dwg import IConversorDwg
from planos.core.contratos.i_renderizador_marcos import IRenderizadorMarcos
from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.detector_hojas import DetectorHojas
from planos.core.tipos.tipo_entidad import TipoEntidad


def _hoja(i, y):
    pts = (Punto(0, y - 30.5), Punto(43, y - 30.5), Punto(43, y), Punto(0, y))
    return EntidadDibujo(f"h{i}", TipoEntidad.POLILINEA, "ROTULO-BORDE", pts, Caja.de_puntos(pts), cerrada=True)


class _Documento:
    def __init__(self, entidades):
        self._e = entidades

    def entidades(self):
        return self._e

    def caja_de(self, ids):
        cajas = [e.caja for e in self._e if e.id in set(ids)]
        return Caja.union(cajas) if cajas else None


class _Fabrica:
    def __init__(self, documento):
        self.documento, self.abiertos = documento, []

    def abrir(self, ruta, nombre):
        self.abiertos.append(ruta)
        return self.documento


class _Renderizador(IRenderizadorMarcos):
    def __init__(self):
        self.llamadas = 0

    def png(self, documento, zona, ancho_px):
        raise AssertionError("debe usar pngs (una sola pasada)")

    def pngs(self, documento, zonas, ancho_px):
        self.llamadas += 1
        return [b"png"] * len(zonas)


class _Conversor(IConversorDwg):
    def __init__(self):
        self.convertidos = []

    def dwg_a_dxf(self, ruta_dwg, ruta_dxf):
        self.convertidos.append((ruta_dwg, ruta_dxf))
        open(ruta_dxf, "w").close()

    def dxf_a_dwg(self, ruta_dxf, ruta_dwg):
        raise AssertionError("no se escribe ningún DWG al ver hojas")


def _caso(tmp_path, entidades, conversor=None):
    fabrica, rend = _Fabrica(_Documento(entidades)), _Renderizador()
    uso = RenderizarHojas(conversor, fabrica, rend, DetectorHojas(43 / 30.5), str(tmp_path / "cache"))
    return uso, fabrica, rend


def test_hojas_pedidas_en_una_sola_pasada(tmp_path):
    dxf = tmp_path / "p.dxf"
    dxf.write_text("")
    uso, _, rend = _caso(tmp_path, [_hoja(1, 0), _hoja(2, -30.5), _hoja(3, -61)])
    imgs = uso.ejecutar(str(dxf), 800, hojas=[3, 1])
    assert [i.numero for i in imgs] == [3, 1] and rend.llamadas == 1
    with pytest.raises(ValueError):
        uso.ejecutar(str(dxf), 800, hojas=[4])


def test_sin_hojas_dibuja_todo(tmp_path):
    dxf = tmp_path / "p.dxf"
    dxf.write_text("")
    pts = (Punto(0, 0), Punto(5, 1))
    linea = EntidadDibujo("l", TipoEntidad.LINEA, "X", pts, Caja.de_puntos(pts))
    uso, _, _ = _caso(tmp_path, [linea])
    imgs = uso.ejecutar(str(dxf), 800)
    assert len(imgs) == 1 and imgs[0].numero == 0 and imgs[0].zona == Caja(0, 0, 5, 1)


def test_un_dwg_se_ve_desde_una_copia_en_cache_sin_tocar_el_original(tmp_path):
    dwg = tmp_path / "entrega.dwg"
    dwg.write_bytes(b"original")
    conversor = _Conversor()
    uso, fabrica, _ = _caso(tmp_path, [_hoja(1, 0)], conversor)
    uso.ejecutar(str(dwg), 800)
    uso.ejecutar(str(dwg), 800)
    assert len(conversor.convertidos) == 1  # la segunda vez usa la caché
    assert fabrica.abiertos[0].startswith(str(tmp_path / "cache")) and dwg.read_bytes() == b"original"


def test_dwg_sin_autocad_se_explica(tmp_path):
    dwg = tmp_path / "x.dwg"
    dwg.write_bytes(b"x")
    uso, _, _ = _caso(tmp_path, [])
    with pytest.raises(RuntimeError, match="AutoCAD"):
        uso.ejecutar(str(dwg), 800)
