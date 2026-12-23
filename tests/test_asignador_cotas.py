from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.grupo_etiquetado import GrupoEtiquetado
from planos.core.modelos.punto import Punto
from planos.core.servicios.asignador_cotas import AsignadorCotas
from planos.core.tipos.tipo_entidad import TipoEntidad


def test_la_cota_va_a_la_zapata_que_mide_aunque_este_pegada_a_la_vecina():
    def rect(i, x0, x1):
        c = Caja(x0, 0, x1, 0.55)
        return EntidadDibujo(i, TipoEntidad.POLILINEA, "CIM_GEOMETRIA", (Punto(x0, 0), Punto(x1, 0.55)), c)

    ents = [rect("a", 0, 5), rect("b", 5.6, 9)]
    c2, c5 = GrupoEtiquetado("C2", Punto(0, 1), ["a"]), GrupoEtiquetado("C5", Punto(5.6, 1), ["b"])
    cota = EntidadDibujo("k", TipoEntidad.COTA, "CIM_COTAS", (Punto(5.5, 0.55), Punto(5, 0), Punto(5, 0.55)), Caja(5.05, 0, 5.55, 0.55), "55")
    assert AsignadorCotas().asignar([c2, c5], [cota], ents) == []
    assert "k" in c2.ids and "k" not in c5.ids


def test_la_linea_de_extension_sigue_a_su_cota_y_no_al_despiece_mas_cercano():
    # Error encontrado en EST-0381: tres líneas de la zapata C5 quedaron en el despiece de C4 y C9.
    def linea(i, x, y0, y1):
        return EntidadDibujo(i, TipoEntidad.LINEA, "CIM_COTAS", (Punto(x, y0), Punto(x, y1)), Caja(x, y0, x, y1))

    cota = EntidadDibujo("k", TipoEntidad.COTA, "CIM_COTAS", (Punto(1.7, -0.5), Punto(0, 0), Punto(1.7, 0)), Caja(0, -0.55, 1.7, -0.4), "170")
    c4, c5 = GrupoEtiquetado("C4 y C9", Punto(0, -1), ["z"]), GrupoEtiquetado("C5", Punto(0, 1), ["k"])
    perdidas = AsignadorCotas().asignar_prolongaciones([c4, c5], [linea("a", 0, -0.4, -0.2), linea("b", 1.7, -0.4, -0.2), linea("x", 5, 0, 1)], [cota])
    assert c5.ids == ["k", "a", "b"] and c4.ids == ["z"] and perdidas == ["x"]
