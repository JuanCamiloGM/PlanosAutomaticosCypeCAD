from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.asignador_por_etiquetas import AsignadorPorEtiquetas
from planos.core.tipos.tipo_entidad import TipoEntidad


def ent(i, x0, y0, x1, y1):
    return EntidadDibujo(i, TipoEntidad.LINEA, "X", (Punto(x0, y0), Punto(x1, y1)), Caja(x0, y0, x1, y1))


def test_pieza_lejana_a_la_derecha_pertenece_al_dibujo_largo_de_su_fila():
    # Pórtico 1 largo (abajo) y Pórtico 2 corto (arriba a la derecha). La sección del pórtico 1,
    # al final de la fila, no debe irse al pórtico 2 aunque su etiqueta esté más cerca.
    etiquetas = [("P1", Punto(0, 2.1)), ("P2", Punto(18, 6.1))]
    ents = [ent("viga1", 0, 0, 20, 2), ent("seccion1", 21, 0.5, 22, 1.8), ent("viga2", 18, 4, 22, 6)]
    grupos, sin, problemas = AsignadorPorEtiquetas().asignar(etiquetas, ents)
    por = {g.etiqueta: set(g.ids) for g in grupos}
    assert por["P1"] == {"viga1", "seccion1"} and por["P2"] == {"viga2"}
    assert not sin and not problemas


def test_seccion_va_al_alzado_de_su_izquierda_aunque_este_junto_a_otra_etiqueta():
    # La sección del pórtico corto P2 queda pegada a la etiqueta de P3 (a su derecha).
    etiquetas = [("P2", Punto(0, 3.1)), ("P3", Punto(4.0, 3.1))]
    seccion = EntidadDibujo("sec2", TipoEntidad.POLILINEA, "SEC_CONT_VIG_HORMIGON_SECCION",
                            (Punto(3.6, 1), Punto(3.95, 2)), Caja(3.6, 1, 3.95, 2))
    alzado = lambda i, x0, x1: EntidadDibujo(i, TipoEntidad.LINEA, "ALZ_CONT_VIG_HORMIGON", (Punto(x0, 0.5), Punto(x1, 3.0)), Caja(x0, 0.5, x1, 3.0))  # noqa: E731
    ents = [alzado("viga2", 0, 3.0), seccion, alzado("viga3", 4.0, 9.0)]
    grupos, sin, _ = AsignadorPorEtiquetas().asignar(etiquetas, ents, es_lateral=lambda e: e.capa.startswith("SEC"),
                                         es_principal=lambda e: e.capa.startswith("ALZ"))
    por = {g.etiqueta: set(g.ids) for g in grupos}
    assert por["P2"] == {"viga2", "sec2"} and por["P3"] == {"viga3"} and not sin
