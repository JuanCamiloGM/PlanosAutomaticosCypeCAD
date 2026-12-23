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
