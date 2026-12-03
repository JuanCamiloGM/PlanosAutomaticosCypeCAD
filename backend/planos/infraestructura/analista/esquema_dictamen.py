class EsquemaDictamen:
    """Esquema JSON que debe cumplir la respuesta del analista con IA (salida estructurada)."""

    @staticmethod
    def json_schema() -> dict:
        texto = {"type": "string"}
        return {
            "type": "object",
            "properties": {
                "resumen": texto,
                "recomendaciones": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "clave": texto,
                            "opcion": texto,
                            "justificacion": texto,
                            "confianza": {"type": "string", "enum": ["alta", "media", "baja"]},
                        },
                        "required": ["clave", "opcion", "justificacion", "confianza"],
                        "additionalProperties": False,
                    },
                },
                "orientaciones": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "nivel": texto,
                            "orientacion": {"type": "string", "enum": ["vertical", "horizontal", "indeterminada"]},
                            "justificacion": texto,
                        },
                        "required": ["nivel", "orientacion", "justificacion"],
                        "additionalProperties": False,
                    },
                },
                "observaciones": {"type": "array", "items": texto},
            },
            "required": ["resumen", "recomendaciones", "orientaciones", "observaciones"],
            "additionalProperties": False,
        }
