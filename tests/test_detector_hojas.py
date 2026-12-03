from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.detector_hojas import DetectorHojas
from planos.core.tipos.tipo_entidad import TipoEntidad


def _rect(i, x0, y0, x1, y1, cerrada=True):
    pts = (Punto(x0, y0), Punto(x1, y0), Punto(x1, y1), Punto(x0, y1))
    return EntidadDibujo(str(i), TipoEntidad.POLILINEA, "ROTULO-BORDE", pts, Caja.de_puntos(pts), cerrada=cerrada)


def test_detecta_hojas_apiladas_en_orden_y_descarta_el_marco_interno():
    ents = []
    for n in range(3):  # tres hojas de 43 x 30.5 apiladas hacia abajo, con su marco interno
        y = -n * 30.5
        ents.append(_rect(f"h{n}", 0, y - 30.5, 43, y))
        ents.append(_rect(f"m{n}", 1.25, y - 29.25, 41.75, y - 1.25))
    ents.append(_rect("zap", 5, -5, 6.4, -4))  # una zapata con la misma proporción, pequeña
    ents.append(_rect("abierta", 0, -200, 43, -169.5, cerrada=False))
    hojas = DetectorHojas(43 / 30.5).detectar(ents)
    assert [round(h.ymax, 2) for h in hojas] == [0, -30.5, -61]
    assert all(round(h.ancho, 2) == 43 for h in hojas)


def test_sin_hojas_devuelve_vacio():
    assert DetectorHojas(43 / 30.5).detectar([_rect("x", 0, 0, 10, 1)]) == []
