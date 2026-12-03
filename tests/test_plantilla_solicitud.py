from planos.aplicacion.plantilla_solicitud import PlantillaSolicitud
from planos.core.modelos.analisis_proyecto import AnalisisProyecto
from planos.core.modelos.decision import Decision
from planos.core.modelos.dictamen_analista import DictamenAnalista
from planos.core.modelos.losa_cype import LosaCype
from planos.core.modelos.opcion_decision import OpcionDecision
from planos.core.modelos.proyecto_localizado import ProyectoLocalizado
from planos.core.modelos.sugerencia_orientacion import SugerenciaOrientacion
from planos.core.tipos.tipo_decision import TipoDecision


def _analisis():
    proyecto = ProyectoLocalizado(r"C:\x\EST-0390", "EST-0390", "x", None)
    a = AnalisisProyecto(proyecto, niveles=["N+2.70", "N+5.40", "N+8.10"])
    a.losas = {"N+2.70": LosaCype("N+2.70", 0.82, 0.12, 0.45), "N+5.40": LosaCype("N+5.40", 0.82, 0.12, 0.45)}
    decision = Decision(
        "nivel:N+2.70", TipoDecision.NIVEL_DUPLICADO, "¿Cuál va?", "",
        (OpcionDecision("A", "EST#1"), OpcionDecision("B", "EST#2")), "B", "más vigas",
    )
    a.dictamen = DictamenAnalista("r", [decision], [SugerenciaOrientacion("N+5.40", "horizontal", "luz corta en X")])
    return a


def test_borrador_nunca_trae_numeracion_y_usa_lo_que_se_sabe():
    p = PlantillaSolicitud({"disenador": "ING. X", "matricula_disenador": "123"})
    a = _analisis()
    b = p.construir(a)
    assert b["numeracion"] is None
    assert b["rotulo"]["codigo"] == "EST-0390" and b["rotulo"]["disenador"] == "ING. X"
    assert [x["nivel"] for x in b["placas"]] == ["N+2.70", "N+5.40"]
    assert b["placas"][0]["orientacion"] is None and b["placas"][1]["orientacion"] == "horizontal"
    assert b["respuestas"] == {"nivel:N+2.70": "B"}


def test_pendientes_piden_lo_que_es_del_usuario():
    p = PlantillaSolicitud({})
    a = _analisis()
    pend = " | ".join(p.pendientes(a, p.construir(a)))
    assert "Numeración de ejes" in pend
    assert "Orientación de viguetas en N+2.70" in pend and "N+5.40 (vertical" not in pend
    assert "Placa aligerada de N+8.10" in pend
    assert "nivel:N+2.70" in pend
