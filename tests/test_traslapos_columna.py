"""Regla del usuario (2026-12-23): la sección de la columna es la que no tiene traslapos."""

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.despiece_columna import DespieceColumna
from planos.core.modelos.seccion_columna import SeccionColumna
from planos.core.modelos.tramo_barra import TramoBarra
from planos.core.servicios.calculador_barras_columna import CalculadorBarrasColumna
from planos.core.servicios.selector_secciones_columna import SelectorSeccionesColumna

CALCULADOR = CalculadorBarrasColumna(ConfigCype())
# EST-0377, C1: barras de 14#4 con traslapos alternados.
C1 = [TramoBarra(n, "#4", (a, b)) for n, a, b in
      ((7, -0.32, 2.17), (7, -0.32, 5.77), (7, 1.35, 9.10), (7, 4.95, 10.55), (7, 8.30, 10.54))]


def _neta(tramos, y, *barras):
    return CALCULADOR.sin_traslapo((*barras, "a 35", "b 50"), tramos, y)


def test_el_corte_en_traslapo_se_reconoce():
    assert _neta(C1, 1.95, "21#4") == ("14#4", "a 35", "b 50")
    assert _neta(C1, 5.55, "21#4") == ("14#4", "a 35", "b 50")


def test_el_corte_limpio_y_el_remate_de_arriba_no_cambian():
    assert _neta(C1, -0.16, "14#4") == ("14#4", "a 35", "b 50")
    assert _neta(C1, 9.8, "14#4") == ("14#4", "a 35", "b 50")


def test_cada_diametro_se_traslapa_con_el_suyo():
    # EST-0376, C6: la #4 arranca más arriba que la #6; la #6 ya está traslapada en 1.07.
    tramos = [TramoBarra(4, d, h) for d, h in
              (("#4", (-0.32, 1.97)), ("#6", (-0.32, 2.17)), ("#6", (1.06, 5.46)), ("#4", (1.25, 5.25)))]
    assert _neta(tramos, 1.07, "4#4", "8#6") == ("4#4", "4#6", "a 35", "b 50")


def test_un_gancho_devuelto_no_es_mas_refuerzo():
    assert _neta([TramoBarra(8, "#4", (-0.22, 0.55, 0.55, 0.15))], 0.3, "16#4") == ("8#4", "a 35", "b 50")


def test_un_refuerzo_adicional_de_verdad_se_conserva():
    # 4#6 que nacen en el segundo piso sin reemplazar a ninguna.
    tramos = [TramoBarra(8, "#5", (0.0, 9.0)), TramoBarra(4, "#6", (3.0, 9.0))]
    assert _neta(tramos, 5.0, "8#5", "4#6") == ("4#6", "8#5", "a 35", "b 50")


def test_si_la_cuenta_no_da_igual_a_la_de_cype_no_se_descarta_nada():
    assert _neta(C1, 1.95, "20#4") == ("20#4", "a 35", "b 50")
    assert _neta([], 1.95, "21#4") == ("21#4", "a 35", "b 50")


def _despiece(*cortes):
    caja = Caja(0, 0, 1, 1)
    secciones = tuple(SeccionColumna(letra, (letra,), (), (), caja, y, firma, "c/8", neta) for letra, y, firma, neta in cortes)
    return DespieceColumna("C1", ("C1",), (), (), (), secciones, caja, caja, caja, 0.0, 0.0)


def test_solo_queda_la_seccion_sin_traslapo():
    d = _despiece(("A", -0.2, ("14#5",), ("14#5",)), ("B", 1.4, ("21#5",), ("14#5",)), ("C", 2.2, ("14#5",), ("14#5",)))
    assert [s.letra for s in SelectorSeccionesColumna().distintas(d)] == ["C"]


def test_la_de_la_zapata_antes_que_una_con_traslapo():
    d = _despiece(("A", -0.2, ("14#4",), ("14#4",)), ("B", 1.9, ("21#4",), ("14#4",)))
    assert [s.letra for s in SelectorSeccionesColumna().distintas(d)] == ["A"]


def test_si_todas_tienen_traslapo_va_una_y_no_ninguna():
    d = _despiece(("B", 1.9, ("21#4",), ("14#4",)), ("C", 5.0, ("21#4",), ("14#4",)))
    assert [s.letra for s in SelectorSeccionesColumna().distintas(d)] == ["B"]
