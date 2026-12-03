from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.punto import Punto
from planos.infraestructura.dibujo.fabrica_documentos_ezdxf import FabricaDocumentosEzdxf


def test_antes_de_guardar_se_quitan_solo_las_capas_vacias():
    doc = FabricaDocumentosEzdxf().nuevo("salida")
    doc.asegurar_capa(DefCapa("ZAPATAS", 3, agentes=("zapatas",)))
    doc.asegurar_capa(DefCapa("VIGUETAS", 140, agentes=("placa_aligerada",)))
    doc.asegurar_capa(DefCapa("VIGUETAS-TEXTO", 140, agentes=("placa_aligerada",)))
    doc.agregar_linea(Punto(0, 0), Punto(1, 0), "ZAPATAS", "zapatas")
    assert doc.eliminar_capas_vacias() == ["VIGUETAS", "VIGUETAS-TEXTO"]
    assert doc.capas_presentes() == {"ZAPATAS"}
    assert doc.eliminar_capas_vacias() == []
