import pytest

from planos.core.servicios.calculador_riostras import CalculadorRiostras

REGLA = CalculadorRiostras(factor_espesor=10.0, separacion_maxima=4.0)


def test_separacion_maxima_es_10_espesores_o_4_metros():
    assert REGLA.separacion_maxima(0.45) == pytest.approx(4.0)
    assert REGLA.separacion_maxima(0.35) == pytest.approx(3.5)


@pytest.mark.parametrize("luz, espesor, cantidad", [(3.0, 0.45, 0), (4.0, 0.45, 0), (4.25, 0.45, 1), (4.25, 0.35, 1), (8.5, 0.45, 2), (7.5, 0.35, 2)])
def test_minimo_de_riostras_y_ninguna_separacion_pasa_el_maximo(luz, espesor, cantidad):
    riostras = REGLA.posiciones(0.0, luz, espesor, 0.10)
    assert len(riostras) == cantidad
    bordes = [0.0] + [v for r in riostras for v in r] + [luz]
    libres = [bordes[k + 1] - bordes[k] for k in range(0, len(bordes) - 1, 2)]
    assert max(libres) <= REGLA.separacion_maxima(espesor) + 1e-9
    assert max(libres) - min(libres) < 1e-9  # repartidas por igual
