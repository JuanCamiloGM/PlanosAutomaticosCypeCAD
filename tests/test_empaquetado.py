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
