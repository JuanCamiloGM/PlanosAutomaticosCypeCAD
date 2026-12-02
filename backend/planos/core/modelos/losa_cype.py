from dataclasses import dataclass


@dataclass(frozen=True)
class LosaCype:
    """Datos de la 'Tabla de características de la losa de viguetas' que exporta CYPE."""

    nivel: str
    intereje: float | None
    ancho_nervio: float | None
    altura_total: float | None
