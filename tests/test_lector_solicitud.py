import pytest

from planos.aplicacion.lector_solicitud import LectorSolicitud
from planos.aplicacion.solicitud_invalida import SolicitudInvalida
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion


def _valida(**cambios):
    d = {
        "carpeta": r"C:\x\EST-0390",
        "rotulo": {"codigo": "EST-0390", "lineas_proyecto": ["CASA", "GIRON"], "anio": "2026"},
        "numeracion": {"letras_en": "vertical", "sentido_x": "creciente", "sentido_y": "decreciente"},
        "placas": [{"nivel": "N+2.70", "ancho_vigueta": 0.12, "altura_placa": 0.45, "separacion_ejes": 0.82, "orientacion": "vertical"}],
        "respuestas": {"nivel:N+3.00": "EST#13"},
    }
    d.update(cambios)
    return d


def test_lee_solicitud_completa():
    s = LectorSolicitud().leer(_valida())
    assert s.datos.codigo_rotulo == "EST-0390-SG"
    assert s.numeracion.letras_en is Orientacion.VERTICAL
    assert s.numeracion.sentido_y is SentidoNumeracion.DECRECIENTE
    assert s.placas["N+2.70"].orientacion is Orientacion.VERTICAL
    assert s.respuestas == {"nivel:N+3.00": "EST#13"}


def test_la_numeracion_de_ejes_nunca_se_supone():
    with pytest.raises(SolicitudInvalida) as ex:
        LectorSolicitud().leer(_valida(numeracion=None))
    assert any("numeracion" in e for e in ex.value.errores)


def test_junta_todos_los_errores():
    malo = _valida(
        rotulo={"codigo": "0390", "lineas_proyecto": [], "anio": "26"},
        placas=[{"nivel": "N+2.70", "ancho_vigueta": 0.12, "altura_placa": 0.45, "separacion_ejes": 0.82, "orientacion": None}],
    )
    with pytest.raises(SolicitudInvalida) as ex:
        LectorSolicitud().leer(malo)
    assert len(ex.value.errores) == 4  # código, líneas, año y orientación de la placa
