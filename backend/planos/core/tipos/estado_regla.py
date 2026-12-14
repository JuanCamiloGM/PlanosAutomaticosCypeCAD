from enum import Enum


class EstadoRegla(Enum):
    """Resultado de verificar una regla en un plano generado."""

    CUMPLE = "cumple"
    FALLA = "falla"
    NO_APLICA = "no_aplica"  # el plano no tiene lo que la regla revisa (p. ej. sin placa aligerada)
    VISUAL = "visual"  # no se mide: la revisa el orquestador en las imágenes con la lista de reglas
