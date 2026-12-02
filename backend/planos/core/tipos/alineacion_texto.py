from enum import Enum


class AlineacionTexto(Enum):
    """Punto de inserción de un texto respecto a su contenido."""

    IZQUIERDA_ABAJO = "izquierda_abajo"
    CENTRO_ABAJO = "centro_abajo"
    CENTRO_MEDIO = "centro_medio"
    IZQUIERDA_MEDIO = "izquierda_medio"
    IZQUIERDA_ARRIBA = "izquierda_arriba"
    CENTRO_ARRIBA = "centro_arriba"
