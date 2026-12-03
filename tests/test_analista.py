import json
from types import SimpleNamespace

import anthropic

from planos.core.modelos.caja import Caja
from planos.core.modelos.expediente_proyecto import ExpedienteProyecto
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.servicios.aplicador_decisiones import AplicadorDecisiones
from planos.core.servicios.detector_decisiones import DetectorDecisiones
from planos.core.tipos.origen_decision import OrigenDecision
from planos.core.tipos.tipo_marco import TipoMarco
from planos.infraestructura.analista.analista_claude import AnalistaClaude


def marco(indice, titulo, vigas):
    return Marco("EST", indice, Caja(0, 0, 1, 1), TipoMarco.PLANTA_PISO, titulo, (str(indice),), tuple(vigas))


FUENTES = [FuenteCype("EST", "EST.DWG", "EST.dxf", 1.0, (
    marco(0, "N+3.00", [f"V-1{i:02d}" for i in range(1, 33)]),
    marco(13, "N+3.00", [f"V-1{i:02d}" for i in range(33, 85)]),
    marco(14, "N+6.00", ["V-201", "V-202"]),
))]


def test_detecta_nivel_repetido_con_opciones_y_regla_conservadora():
    decisiones = DetectorDecisiones().detectar(FUENTES, {})
    assert [d.clave for d in decisiones] == ["nivel:N+3.00"]
    d = decisiones[0]
    assert [o.id for o in d.opciones] == ["todas", "solo:EST#0", "solo:EST#13"]
    assert d.recomendada == "todas" and d.origen_recomendacion is OrigenDecision.REGLA
    assert d.opcion("solo:EST#13").excluir == ("EST#0",)


def test_aplicar_respuestas_excluye_marcos_y_registra_quien_decidio():
    decisiones = DetectorDecisiones().detectar(FUENTES, {})
    fuentes, registro, problemas = AplicadorDecisiones().aplicar(FUENTES, decisiones, {"nivel:N+3.00": "solo:EST#13"})
    assert [m.clave for m in fuentes[0].marcos] == ["EST#13", "EST#14"]
    assert "decidió: usuario" in registro[0] and not problemas
    # Sin respuesta: se aplica la recomendación solo si no descarta nada.
    fuentes, registro, _ = AplicadorDecisiones().aplicar(FUENTES, decisiones, {})
    assert len(fuentes[0].marcos) == 3 and "regla por defecto" in registro[0]


class ClienteFalso:
    def __init__(self, respuesta=None, error=None):
        self.llamadas = []
        self._respuesta, self._error = respuesta, error
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._crear))

    def _crear(self, **kwargs):
        self.llamadas.append(kwargs)
        if self._error:
            raise self._error
        return self._respuesta


def respuesta(datos, stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, model="claude-opus-5-5",
                           content=[SimpleNamespace(type="text", text=json.dumps(datos))])


def expediente():
    decisiones = DetectorDecisiones().detectar(FUENTES, {})
    return ExpedienteProyecto("EST-0386", [], [{"nivel": "N+3.00"}, {"nivel": "N+6.00"}], [], decisiones,
                              [("marco EST#0", b"\x89PNG")])


def test_analista_claude_aplica_recomendacion_valida_y_descarta_lo_inventado():
    datos = {
        "resumen": "EST#0 es la planta de vigas de cimentación sin renombrar.",
        "recomendaciones": [{"clave": "nivel:N+3.00", "opcion": "solo:EST#13", "justificacion": "EST#0 no tiene placa", "confianza": "alta"}],
        "orientaciones": [{"nivel": "N+3.00", "orientacion": "vertical", "justificacion": "luces cortas en Y"},
                          {"nivel": "N+99", "orientacion": "horizontal", "justificacion": "nivel inventado"}],
        "observaciones": ["Revisar nombres V-0xx"],
    }
    cliente = ClienteFalso(respuesta(datos))
    d = AnalistaClaude(cliente).analizar(expediente())
    assert d.con_ia and d.decisiones[0].recomendada == "solo:EST#13"
    assert d.decisiones[0].origen_recomendacion is OrigenDecision.IA and d.decisiones[0].confianza == "alta"
    assert [o.nivel for o in d.orientaciones] == ["N+3.00"]  # el nivel inventado se descarta
    llamada = cliente.llamadas[0]
    assert llamada["model"] == "claude-opus-5-5" and llamada["output_config"]["format"]["type"] == "json_schema"
    assert any(b["type"] == "image" for b in llamada["messages"][0]["content"])

    datos["recomendaciones"][0]["opcion"] = "borrar_todo"  # opción que no existe
    d = AnalistaClaude(ClienteFalso(respuesta(datos))).analizar(expediente())
    assert d.decisiones[0].recomendada == "todas" and any("inválida" in o for o in d.observaciones)


def test_analista_claude_cae_a_reglas_si_falla_o_rechaza():
    d = AnalistaClaude(ClienteFalso(error=anthropic.AnthropicError("sin credenciales"))).analizar(expediente())
    assert not d.con_ia and "reglas" in d.nota and d.decisiones[0].recomendada == "todas"
    d = AnalistaClaude(ClienteFalso(respuesta({}, stop="refusal"))).analizar(expediente())
    assert not d.con_ia and "rechazo" in d.nota
