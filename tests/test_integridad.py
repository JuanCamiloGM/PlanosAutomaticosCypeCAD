import ezdxf
import pytest

from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.punto import Punto
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.verificador_integridad import VerificadorIntegridad
from planos.infraestructura.dibujo.documento_ezdxf import DocumentoEzdxf


def fuente():
    doc = ezdxf.new()
    msp = doc.modelspace()
    msp.add_line((0, 0), (1, 0), dxfattribs={"layer": "ALZ_CONT_NUDOS"})
    msp.add_text("V-001", height=0.1, dxfattribs={"layer": "VIG_DIM_VIGAS"}).set_placement((2, 2))
    return DocumentoEzdxf(doc, "FUENTE", solo_lectura=True)


def salida():
    return DocumentoEzdxf(DocumentoEzdxf.nuevo_drawing(), "salida", solo_lectura=False)


CAPAS = {"ZAPATAS": DefCapa("ZAPATAS", 3, agentes=("zapatas",))}


def test_mover_y_reflejar_conserva_integridad():
    f, s = fuente(), salida()
    ids = s.importar(f, [e.id for e in f.entidades()], Transformacion.traslacion(10, 5))
    linea = [e.id for e in s.entidades(capas=["ALZ_CONT_NUDOS"])]
    s.transformar(linea, Transformacion.espejo_horizontal(5.5))
    informe = VerificadorIntegridad().verificar(s, {"FUENTE": f}, CAPAS)
    assert informe.ok and informe.entidades_cype_verificadas == len(ids)


def test_detecta_alteracion_de_un_texto_de_cype():
    f, s = fuente(), salida()
    s.importar(f, [e.id for e in f.entidades()], Transformacion.identidad())
    texto = next(e for e in s.drawing.modelspace() if e.dxftype() == "TEXT")
    texto.dxf.text = "V-999"  # alteración por fuera del contrato
    s._actualizar([texto.dxf.handle])
    informe = VerificadorIntegridad().verificar(s, {"FUENTE": f}, CAPAS)
    assert not informe.ok and "texto" in informe.diferencias[0]


def test_protecciones_del_documento():
    f, s = fuente(), salida()
    with pytest.raises(PermissionError):
        f.agregar_linea(Punto(0, 0), Punto(1, 1), "0", "x")
    ids = s.importar(f, [e.id for e in f.entidades()], Transformacion.identidad())
    with pytest.raises(ValueError):
        s.transformar(ids, Transformacion(a=2.0))  # escalar deformaría el diseño
    texto = [e.id for e in s.entidades(capas=["VIG_DIM_VIGAS"])]
    with pytest.raises(ValueError):
        s.transformar(texto, Transformacion.espejo_horizontal(0))  # texto espejado ilegible
    with pytest.raises(PermissionError):
        s.eliminar_propias(ids, "zapatas")  # nadie borra entidades de CYPE


def test_capa_sin_permiso_se_reporta():
    f, s = fuente(), salida()
    s.asegurar_capa(CAPAS["ZAPATAS"])
    s.agregar_linea(Punto(0, 0), Punto(1, 0), "ZAPATAS", "ejes")
    informe = VerificadorIntegridad().verificar(s, {"FUENTE": f}, CAPAS)
    assert any("sin permiso" in d for d in informe.diferencias)
