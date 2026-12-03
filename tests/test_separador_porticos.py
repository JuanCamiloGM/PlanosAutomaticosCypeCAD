from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.separador_porticos import SeparadorPorticos
from planos.core.tipos.tipo_entidad import TipoEntidad


def e(i, capa, x0, y0, x1, y1, tipo=TipoEntidad.LINEA, texto=None):
    return EntidadDibujo(i, tipo, capa, (Punto(x0, y0),), Caja(x0, y0, x1, y1), texto)


def test_clasifica_porticos_de_concreto_metalicos_y_vacios():
    ents = [
        e("p1", "ALZ_REF_REFERENCIA_PORTICO", 0, 3, 1, 3.1, TipoEntidad.TEXTO, "Pórtico 1"),
        e("c1", "ALZ_CONT_VIG_HORMIGON", 0, 1, 8, 1.5),
        e("p2", "ALZ_REF_REFERENCIA_PORTICO", 0, 10, 1, 10.1, TipoEntidad.TEXTO, "Pórtico 2"),
        e("a2", "ALZ_CONT_VIG_ACERO", 0, 8, 8, 8.1),
        e("p3", "ALZ_REF_REFERENCIA_PORTICO", 30, 10, 31, 10.1, TipoEntidad.TEXTO, "Pórtico 3"),
    ]
    porticos, sin, _ = SeparadorPorticos("ALZ_REF_REFERENCIA_PORTICO").separar(ents)
    por = {p.etiqueta: p for p in porticos}
    assert not por["Pórtico 1"].es_metalico and not por["Pórtico 1"].sin_dibujo
    assert por["Pórtico 2"].es_metalico
    assert por["Pórtico 3"].sin_dibujo
    assert not sin
