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


def test_los_achurados_toman_el_color_de_su_capa():
    import ezdxf  # noqa: F401 - la prueba mira el DXF que se escribe

    doc = FabricaDocumentosEzdxf().nuevo("salida")
    doc.asegurar_capa(DefCapa("ACHURADO FUERTE", 251, agentes=("achurado_columnas",)))
    contorno = [Punto(0, 0), Punto(1, 0), Punto(1, 1), Punto(0, 1)]
    doc.agregar_achurado(contorno, "SOLID", 1.0, "ACHURADO FUERTE", "achurado_columnas")
    doc.agregar_achurado(contorno, "AR-CONC", 0.003, "ACHURADO FUERTE", "achurado_columnas")
    assert {h.dxf.color for h in doc.drawing.modelspace().query("HATCH")} == {256}  # PorCapa


def test_la_plantilla_manda_en_el_aspecto_de_las_capas():
    doc = FabricaDocumentosEzdxf().nuevo("salida")
    doc.asegurar_capa(DefCapa("VIG_CARAS", 5, agentes=("todos",)))
    doc.agregar_linea(Punto(0, 0), Punto(1, 0), "VIG_CARAS", "x")
    cambiadas = doc.aplicar_propiedades_capas([DefCapa("VIG_CARAS", 4, "Continuous", 0.09), DefCapa("NO_EXISTE", 1)])
    assert cambiadas == ["VIG_CARAS"]
    capa = doc.drawing.layers.get("VIG_CARAS")
    assert capa.dxf.color == 4 and capa.dxf.lineweight == 9


def test_la_plantilla_no_se_pierde_al_cerrar_la_copia_desde_cype():
    """Error encontrado por el inspector (CAP-01): al cerrar la importación, la librería volvía a
    escribir las capas con el color de CYPE y VIG_CARAS quedaba azul en vez del cian de la plantilla."""
    from planos.core.modelos.transformacion import Transformacion

    fabrica = FabricaDocumentosEzdxf()
    cype = fabrica.nuevo("EST")
    cype.asegurar_capa(DefCapa("VIG_CARAS", 5, agentes=("todos",)))
    linea = cype.agregar_linea(Punto(0, 0), Punto(1, 0), "VIG_CARAS", "cype")
    salida = fabrica.nuevo("salida")
    salida.importar(cype, [linea], Transformacion.identidad())
    salida.aplicar_propiedades_capas([DefCapa("VIG_CARAS", 4, "Continuous", 0.09)])
    salida.eliminar_capas_vacias()
    assert salida.propiedades_capas()["VIG_CARAS"].color == 4
