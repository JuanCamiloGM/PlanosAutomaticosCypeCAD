from dataclasses import dataclass

from planos.core.tipos.severidad import Severidad


@dataclass(frozen=True)
class Hallazgo:
    """Observación de un agente para el reporte final."""

    agente: str
    severidad: Severidad
    mensaje: str
    detalle: str = ""
