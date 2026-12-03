from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class PiezaPagina:
    clave: str
    ancho: float
    alto: float
    seccion: str
    grupo: str
    ancla: float = 0.0
