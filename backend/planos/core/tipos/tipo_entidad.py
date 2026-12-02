from enum import Enum


class TipoEntidad(Enum):
    """Tipos de entidad de dibujo que conoce el dominio."""

    LINEA = "linea"
    POLILINEA = "polilinea"
    CIRCULO = "circulo"
    ARCO = "arco"
    TEXTO = "texto"
    MTEXTO = "mtexto"
    COTA = "cota"
    ACHURADO = "achurado"
    BLOQUE = "bloque"
    OTRO = "otro"

    @property
    def es_texto(self) -> bool:
        return self in (TipoEntidad.TEXTO, TipoEntidad.MTEXTO)
