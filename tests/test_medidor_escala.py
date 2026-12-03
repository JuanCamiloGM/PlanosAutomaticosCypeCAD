from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.medidor_escala import MedidorEscala
from planos.core.tipos.tipo_entidad import TipoEntidad


def cota(i, texto, largo, capa="ALZ_COT_LONGITUD_PROYECTADA"):
    return EntidadDibujo(str(i), TipoEntidad.COTA, capa, (Punto(0, 1), Punto(0, 0), Punto(largo, 0)), None, texto)


def test_escala_real_en_metros_y_centimetros():
    ents = [cota(1, "2.45", 2.45), cota(2, "245", 2.45), cota(3, "1.20", 1.2), cota(4, "40", 0.4), cota(5, "3.1", 3.1)]
    assert abs(MedidorEscala().factor(ents) - 1.0) < 1e-9


def test_detecta_dibujo_a_media_escala():
    ents = [cota(i, f"{v:.2f}", v / 2) for i, v in enumerate([2.0, 3.0, 4.5, 1.2, 6.0])]
    assert abs(MedidorEscala().factor(ents) - 2.0) < 1e-9


def test_pocas_cotas_no_decide():
    assert MedidorEscala().factor([cota(1, "2", 2)]) is None


def test_ignora_cotas_de_secciones_dibujadas_a_1_25():
    alzado = [cota(i, f"{v:.2f}", v) for i, v in enumerate([2.0, 3.0, 4.5, 1.2, 6.0])]
    secciones = [cota(10 + i, "40", 0.8, "SEC_COTAS_SEC_DIM_VIGA") for i in range(20)]
    assert abs(MedidorEscala().factor(alzado + secciones) - 1.0) < 1e-9
