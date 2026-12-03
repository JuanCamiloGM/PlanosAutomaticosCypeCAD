from __future__ import annotations
from dataclasses import dataclass
from planos.core.modelos.zapata import Zapata


@dataclass(frozen=True)
class ResultadoReconstruccion:
    """Zapatas con contorno completo y lo que no se pudo reconstruir."""

    zapatas: list[Zapata]
    errores: list[str]
