from planos.core.modelos.elemento_empaque import Elemento
from planos.core.servicios.empaquetador_estantes import EmpaquetadorEstantes
from planos.core.modelos.pieza_pagina import PiezaPagina
from planos.core.servicios.paginador import Paginador


def test_filas_en_orden_y_adelanta_solo_del_mismo_grupo():
    e = [Elemento("V1", 6, 1, "p1"), Elemento("V2", 6, 1, "p1"), Elemento("V3", 2, 1, "p1"), Elemento("V4", 3, 1, "p2")]
    u = {x.clave: x for x in EmpaquetadorEstantes().empaquetar(e, 10, 0.5)}
    assert u["V1"].fila == 0 and u["V3"].fila == 0  # V3 (mismo piso) llena el hueco
    assert u["V2"].fila == 1


def test_cada_seccion_empieza_hoja_nueva():
    piezas = [PiezaPagina("a", 5, 5, "cim", "g"), PiezaPagina("b", 5, 5, "plantas", "g")]
    c = {x.clave: x for x in Paginador(EmpaquetadorEstantes()).paginar(piezas, 30, 20, 0.5)}
    assert c["a"].hoja == 0 and c["b"].hoja == 1


def test_fila_alineada_por_eje_de_viga():
    # A: eje a 1.0 m del borde superior; B: eje a 2.5 m. Deben quedar con el eje a la misma altura.
    e = [Elemento("A", 5, 3, "p1", ancla=1.0), Elemento("B", 5, 4, "p1", ancla=2.5)]
    u = {x.clave: x for x in EmpaquetadorEstantes().empaquetar(e, 20, 0.3)}
    assert u["A"].fila == u["B"].fila == 0
    assert abs((u["A"].y_sup - 1.0) - (u["B"].y_sup - 2.5)) < 1e-9
    assert u["A"].desfase == 1.5 and u["B"].desfase == 0.0


def test_el_cuadro_junto_a_columnas_queda_arriba_y_no_en_la_base():
    # Error encontrado: el cuadro se colgaba de la base de las columnas y tapaba el rótulo.
    e = [Elemento("C1", 5, 20, "columnas", 18.0, "columna"), Elemento("cuadro", 5, 9, "cuadro", 0.0, "cuadro")]
    u = {x.clave: x for x in EmpaquetadorEstantes().empaquetar(e, 20, 0.3)}
    assert u["cuadro"].fila == 0 and u["cuadro"].desfase == 0.0
