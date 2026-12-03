from __future__ import annotations

import base64
import json

import anthropic

from planos.core.contratos.i_analista_proyecto import IAnalistaProyecto
from planos.core.modelos.dictamen_analista import DictamenAnalista
from planos.core.modelos.expediente_proyecto import ExpedienteProyecto
from planos.core.modelos.sugerencia_orientacion import SugerenciaOrientacion
from planos.core.tipos.origen_decision import OrigenDecision
from planos.infraestructura.analista.esquema_dictamen import EsquemaDictamen
from planos.infraestructura.analista.instrucciones_analista import InstruccionesAnalista


class AnalistaClaude(IAnalistaProyecto):
    """Analista con IA (Claude). Lee el expediente y las imágenes de las plantas y recomienda
    una opción por decisión, con justificación. Toda respuesta se valida: una opción que no
    existe se descarta y queda la recomendación de las reglas. Si la API falla, se cae al
    análisis por reglas y se dice por qué; nunca se detiene la corrida."""

    MODELO = "claude-opus-5-5"

    def __init__(self, cliente: anthropic.Anthropic | None = None, modelo: str = MODELO, esfuerzo: str = "high") -> None:
        self._cliente = cliente
        self._modelo = modelo
        self._esfuerzo = esfuerzo

    def analizar(self, expediente: ExpedienteProyecto) -> DictamenAnalista:
        try:
            cliente = self._cliente or anthropic.Anthropic()
            respuesta = cliente.beta.messages.create(
                model=self._modelo,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                output_config={
                    "effort": self._esfuerzo,
                    "format": {"type": "json_schema", "schema": EsquemaDictamen.json_schema()},
                },
                system=InstruccionesAnalista.TEXTO,
                messages=[{"role": "user", "content": self._contenido(expediente)}],
            )
        except anthropic.AuthenticationError:
            return self._sin_ia(expediente, "La clave de Claude no es válida: se usó el análisis por reglas")
        except anthropic.RateLimitError:
            return self._sin_ia(expediente, "Claude está saturado (límite de uso): se usó el análisis por reglas")
        except anthropic.APIStatusError as ex:
            return self._sin_ia(expediente, f"Error de la API de Claude ({ex.status_code}): se usó el análisis por reglas")
        except anthropic.APIConnectionError:
            return self._sin_ia(expediente, "Sin conexión con Claude: se usó el análisis por reglas")
        except anthropic.AnthropicError as ex:
            return self._sin_ia(expediente, f"Claude no está configurado ({ex}): se usó el análisis por reglas")
        if respuesta.stop_reason == "refusal":
            return self._sin_ia(expediente, "Claude no respondió (rechazo): se usó el análisis por reglas")
        if respuesta.stop_reason == "max_tokens":
            return self._sin_ia(expediente, "La respuesta de Claude quedó incompleta: se usó el análisis por reglas")
        texto = next((b.text for b in respuesta.content if b.type == "text"), "")
        try:
            datos = json.loads(texto)
        except json.JSONDecodeError:
            return self._sin_ia(expediente, "La respuesta de Claude no fue JSON válido: se usó el análisis por reglas")
        return self._dictamen(expediente, datos, respuesta.model)

    def _contenido(self, e: ExpedienteProyecto) -> list[dict]:
        bloques: list[dict] = []
        for descripcion, png in e.imagenes:
            bloques.append({"type": "text", "text": f"Imagen: {descripcion}"})
            bloques.append({
                "type": "image",
                "source": {"type": "base64", "media_type": "image/png", "data": base64.standard_b64encode(png).decode("ascii")},
            })
        hechos = {
            "proyecto": e.codigo,
            "dwg_de_cype": e.fuentes,
            "niveles": e.niveles,
            "avisos_del_inventario": e.avisos,
            "decisiones": [
                {
                    "clave": d.clave,
                    "pregunta": d.pregunta,
                    "contexto": d.contexto,
                    "opciones": [{"id": o.id, "etiqueta": o.etiqueta} for o in d.opciones],
                    "recomendacion_por_regla": d.recomendada,
                }
                for d in e.decisiones
            ],
        }
        bloques.append({
            "type": "text",
            "text": "Expediente del proyecto (JSON):\n" + json.dumps(hechos, ensure_ascii=False, indent=1)
            + "\n\nRecomienda una opción para cada decisión, sugiere la orientación de viguetas de cada nivel "
            "y anota observaciones que el ingeniero deba revisar.",
        })
        return bloques

    def _dictamen(self, e: ExpedienteProyecto, datos: dict, modelo: str) -> DictamenAnalista:
        por_clave = {r.get("clave"): r for r in datos.get("recomendaciones", [])}
        decisiones = []
        observaciones = list(datos.get("observaciones", []))
        for d in e.decisiones:
            r = por_clave.get(d.clave)
            if r and d.opcion(r.get("opcion", "")) is not None:
                decisiones.append(d.con_recomendacion(r["opcion"], r.get("justificacion", ""), OrigenDecision.IA, r.get("confianza", "")))
            else:
                decisiones.append(d)
                if r:
                    observaciones.append(f"La IA propuso una opción inválida para '{d.clave}'; se mantiene la regla")
        niveles = {n.get("nivel") for n in e.niveles}
        orientaciones = [
            SugerenciaOrientacion(o["nivel"], o["orientacion"], o.get("justificacion", ""))
            for o in datos.get("orientaciones", [])
            if o.get("nivel") in niveles
        ]
        return DictamenAnalista(
            resumen=datos.get("resumen", ""),
            decisiones=decisiones,
            orientaciones=orientaciones,
            observaciones=observaciones,
            con_ia=True,
            modelo=modelo,
        )

    @staticmethod
    def _sin_ia(e: ExpedienteProyecto, nota: str) -> DictamenAnalista:
        return DictamenAnalista(
            resumen=f"Análisis por reglas: {len(e.decisiones)} decisiones de criterio para confirmar.",
            decisiones=list(e.decisiones),
            con_ia=False,
            nota=nota,
        )
