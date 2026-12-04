from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.buscador_corte import BuscadorCorte
from planos.core.tipos.tipo_entidad import TipoEntidad

ELASTICA = "ALZ_REF_COT_LIN_AUX_COTA"


def _linea(i, a, b, capa):
    return EntidadDibujo(i, TipoEntidad.LINEA, capa, (a, b), Caja.de_puntos((a, b)))


def _texto(i, y0, y1):
    return EntidadDibujo(i, TipoEntidad.TEXTO, "ALZ_ARM_LONG_TXT_LONG", (Punto(0, y0),), Caja(0, y0, 1, y1), "5#4")


def test_corta_donde_solo_cruzan_lineas_de_referencia():
    ents = [
        _linea("ref", Punto(0, 0), Punto(0, 3), ELASTICA),  # línea de referencia vertical: puede estirarse
        _texto("t1", 0.0, 1.0),
        _texto("t2", 2.0, 3.0),
    ]
    b = BuscadorCorte((ELASTICA,))
    corte = b.buscar(ents, 0.0, 3.0)
    assert corte is not None and 1.0 < corte < 2.0
    assert [e.id for e in b.cruzan(ents, corte)] == ["ref"]


def test_sin_franja_libre_no_hay_corte():
    ents = [_texto("t", 0.0, 3.0), _linea("arm", Punto(0, 0), Punto(0, 3), "ARM_LONGITUDINAL_#4")]
    assert BuscadorCorte((ELASTICA,)).buscar(ents, 0.0, 3.0) is None
