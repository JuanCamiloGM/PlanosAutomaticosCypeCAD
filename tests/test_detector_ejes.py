from planos.core.modelos.caja import Caja
from planos.core.modelos.config_ejes import ConfigEjes
from planos.core.modelos.numeracion_ejes import NumeracionEjes
from planos.core.servicios.detector_ejes import DetectorEjes
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion as S


def col(x, y):
    return Caja(x - 0.15, y - 0.2, x + 0.15, y + 0.2)


COLUMNAS = [col(0, 0), col(5, 0), col(0, 4), col(5, 4), col(0, 4.8), col(5, 4.8), col(10, 0)]


def nombres(ejes, orientacion):
    return [(e.nombre, round(e.coordenada, 2)) for e in ejes if e.orientacion is orientacion]


def test_letras_en_x_izquierda_a_derecha_y_numeros_abajo_arriba_con_prima():
    ejes = DetectorEjes(ConfigEjes()).detectar(COLUMNAS, NumeracionEjes(Orientacion.VERTICAL, S.CRECIENTE, S.CRECIENTE))
    assert nombres(ejes, Orientacion.VERTICAL) == [("A", 0), ("B", 5), ("C", 10)]
    # 4.0 y 4.8 están a menos de 1 m: el segundo lleva prima.
    assert nombres(ejes, Orientacion.HORIZONTAL) == [("1", 0), ("2", 4), ("2'", 4.8)]


def test_sentidos_invertidos_y_letras_en_y():
    ejes = DetectorEjes(ConfigEjes()).detectar(COLUMNAS, NumeracionEjes(Orientacion.HORIZONTAL, S.DECRECIENTE, S.DECRECIENTE))
    assert nombres(ejes, Orientacion.VERTICAL) == [("1", 10), ("2", 5), ("3", 0)]
    assert nombres(ejes, Orientacion.HORIZONTAL) == [("A", 4.8), ("A'", 4), ("B", 0)]


def test_desfase_menor_que_la_columna_queda_el_eje_con_mas_columnas():
    cols = [col(0, 0), col(0, 3), col(0.1, 6)]  # x=0.1 está desfasada 10 cm
    ejes = DetectorEjes(ConfigEjes()).detectar(cols, NumeracionEjes(Orientacion.VERTICAL, S.CRECIENTE, S.CRECIENTE))
    assert nombres(ejes, Orientacion.VERTICAL) == [("A", 0)]


def test_detecta_dibujos_a_distinta_escala():
    from planos.core.servicios.emparejador_columnas import EmparejadorColumnas
    a = {"C1": Caja(0, 0, 0.225, 0.225), "C2": Caja(3.27, 0, 3.495, 0.225), "C3": Caja(0, 2.8, 0.225, 3.025)}
    b = {"C1": Caja(0, 0, 0.45, 0.45), "C2": Caja(6.54, 0, 6.99, 0.45), "C3": Caja(0, 5.6, 0.45, 6.05)}
    t, problemas, _ = EmparejadorColumnas.traslacion_comun(a, b, 0.001)
    assert t is None and any("distinta escala (factor 0.50)" in p for p in problemas)
