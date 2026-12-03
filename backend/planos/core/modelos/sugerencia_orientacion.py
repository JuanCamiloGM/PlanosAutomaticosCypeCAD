from dataclasses import dataclass


@dataclass(frozen=True)
class SugerenciaOrientacion:
    """Orientación de viguetas propuesta por el analista para un nivel (el usuario confirma)."""

    nivel: str
    orientacion: str  # "vertical" | "horizontal" | "indeterminada"
    justificacion: str
