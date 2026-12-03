from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.decision import Decision
from planos.core.modelos.sugerencia_orientacion import SugerenciaOrientacion


@dataclass
class DictamenAnalista:
    """Lo que el analista concluye sobre un proyecto antes de generar. Solo propone."""

    resumen: str
    decisiones: list[Decision] = field(default_factory=list)
    orientaciones: list[SugerenciaOrientacion] = field(default_factory=list)
    observaciones: list[str] = field(default_factory=list)
    con_ia: bool = False
    modelo: str = ""
    nota: str = ""
    evidencias: list[tuple[str, str]] = field(default_factory=list)  # (descripción, ruta de la imagen)
