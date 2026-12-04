from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto
from planos.core.modelos.segmento import Segmento
from planos.core.servicios.ordenador_panos import OrdenadorPanos
from planos.infraestructura.geometria.geometria_paneles_shapely import GeometriaPanelesShapely


def _rect_caras(x0, y0, x1, y1):
    return [Segmento(Punto(x0, y0), Punto(x1, y0)), Segmento(Punto(x1, y0), Punto(x1, y1)),
            Segmento(Punto(x1, y1), Punto(x0, y1)), Segmento(Punto(x0, y1), Punto(x0, y0))]


def _losa_dos_panos(abierta=0.0):
    """Dos paños de 4x3 separados por una viga de 0.45; las vigas del borde también de 0.45.
    `abierta`: hueco (m) que CYPE deja en las uniones de caras."""
    caras = []
    for y in (0.0, 0.45, 3.45, 3.90):  # caras de las vigas horizontales
        caras.append(Segmento(Punto(0, y), Punto(9.35, y)))
    for x in (0.0, 0.45, 4.45, 4.90, 8.90, 9.35):  # caras de las vigas verticales
        caras.append(Segmento(Punto(x, 0 + abierta), Punto(x, 3.90 - abierta)))
    return caras


def test_los_panos_son_los_huecos_entre_vigas_sin_la_red_de_vigas():
    panos = GeometriaPanelesShapely().panos(_losa_dos_panos(), [], [], 0.7)
    cajas = [Caja.de_puntos(p) for p in panos]
    assert len(panos) == 2  # nunca la franja de las vigas ni un paño que cruce una viga
    assert all(abs(c.ancho - 4.0) < 0.01 and abs(c.alto - 3.0) < 0.01 for c in cajas)


def test_cierra_uniones_que_cype_deja_abiertas_por_milimetros():
    panos = GeometriaPanelesShapely().panos(_losa_dos_panos(abierta=0.01), [], [], 0.7)
    assert len(panos) == 2


def test_numeracion_no_cambia_al_mover_la_planta():
    geo = GeometriaPanelesShapely()
    panos = geo.panos(_losa_dos_panos(), [], [], 0.7)
    orden = [min(p.x for p in pano) for pano in OrdenadorPanos().ordenar(panos)]
    movidos = [[Punto(p.x + 100.0, p.y - 37.3) for p in pano] for pano in panos]
    volver = lambda p: Punto(p.x - 100.0, p.y + 37.3)  # noqa: E731
    orden_movido = [min(volver(p).x for p in pano) for pano in OrdenadorPanos().ordenar(movidos, volver)]
    assert [round(v, 6) for v in orden] == [round(v, 6) for v in orden_movido] == sorted(round(v, 6) for v in orden)
