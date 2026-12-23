from __future__ import annotations
from dataclasses import dataclass


@dataclass(frozen=True)
class PiezaPagina:
    """Bloque a paginar en hojas, con su sección (cimentación, plantas, vigas)."""

    clave: str
    ancho: float
    alto: float
    seccion: str
    grupo: str
    ancla: float = 0.0
    familia: str = ""  # solo se alinean por el ancla los de la misma familia (vigas, columnas...)
