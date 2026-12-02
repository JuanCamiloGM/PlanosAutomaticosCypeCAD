from __future__ import annotations
from dataclasses import dataclass
from planos.core.modelos.zapata import Zapata


@dataclass(frozen=True)
class ResultadoReconstruccion:
    zapatas: list[Zapata]
    errores: list[str]
