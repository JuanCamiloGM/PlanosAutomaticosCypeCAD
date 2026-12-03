from enum import Enum


class TipoDecision(Enum):
    """Decisiones de criterio que el programa no toma solo: las propone y el usuario confirma."""

    NIVEL_DUPLICADO = "nivel_duplicado"
    ESCALA_DISTINTA = "escala_distinta"
