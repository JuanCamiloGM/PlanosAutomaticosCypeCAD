from planos.core.modelos.caja import Caja
from planos.core.modelos.config_zapatas import ConfigZapatas
from planos.core.modelos.punto import Punto as P
from planos.core.modelos.segmento import Segmento as S
from planos.core.servicios.reconstructor_zapatas import ReconstructorZapatas
from planos.core.tipos.forma_zapata import FormaZapata


def test_completa_zapata_cortada_por_viga():
    # Zapata 2x1 con hueco de 0.40 en el borde superior por donde entra una viga vertical.
    segs = [S(P(0, 0), P(2, 0), "a"), S(P(2, 0), P(2, 1), "a"), S(P(2, 1), P(1.2, 1), "a"),
            S(P(0.8, 1), P(0, 1), "b"), S(P(0, 1), P(0, 0), "b")]
    caras = [S(P(0.8, 1), P(0.8, 5)), S(P(1.2, 1), P(1.2, 5))]
    r = ReconstructorZapatas(ConfigZapatas()).reconstruir(segs, {"C1": Caja(0.8, 0.3, 1.2, 0.7)}, caras)
    assert not r.errores
    assert len(r.zapatas) == 1 and r.zapatas[0].caja == Caja(0, 0, 2, 1)
    assert r.zapatas[0].forma is FormaZapata.RECTANGULAR


def test_no_une_dos_zapatas_vecinas_alineadas():
    z1 = [S(P(0, 0), P(1, 0)), S(P(1, 0), P(1, 1)), S(P(1, 1), P(0, 1)), S(P(0, 1), P(0, 0))]
    z2 = [S(P(1.3, 0), P(2.3, 0)), S(P(2.3, 0), P(2.3, 1)), S(P(2.3, 1), P(1.3, 1)), S(P(1.3, 1), P(1.3, 0))]
    viga_horizontal = [S(P(1, 0.3), P(1.3, 0.3)), S(P(1, 0.7), P(1.3, 0.7))]
    cols = {"C1": Caja(0.4, 0.4, 0.6, 0.6), "C2": Caja(1.7, 0.4, 1.9, 0.6)}
    r = ReconstructorZapatas(ConfigZapatas()).reconstruir(z1 + z2, cols, viga_horizontal)
    assert sorted(z.etiqueta for z in r.zapatas) == ["C1", "C2"]


def test_forma_no_rectangular_es_error_y_no_se_dibuja():
    l_forma = [S(P(0, 0), P(2, 0)), S(P(2, 0), P(2, 1)), S(P(2, 1), P(1, 1)), S(P(1, 1), P(1, 2)),
               S(P(1, 2), P(0, 2)), S(P(0, 2), P(0, 0))]
    r = ReconstructorZapatas(ConfigZapatas()).reconstruir(l_forma, {"C1": Caja(0.2, 0.2, 0.5, 0.5)}, [])
    assert not r.zapatas and r.errores
