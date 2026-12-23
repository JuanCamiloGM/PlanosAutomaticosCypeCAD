from enum import Enum


class TipoBloque(Enum):
    """Unidad que se acomoda en las hojas. El orden de declaración es el orden de presentación."""

    PLANTA_CIMENTACION = "planta_cimentacion"
    RESERVA_COLUMNAS = "reserva_columnas"
    DESPIECE_ZAPATA = "despiece_zapata"
    DESPIECE_VCIM = "despiece_vcim"
    DESPIECE_COLUMNA = "despiece_columna"
    DESPIECE_ESCALERA = "despiece_escalera"
    CUADRO_ESPECIFICACIONES = "cuadro_especificaciones"
    PLANTA_PISO = "planta_piso"
    DESPIECE_VIGA = "despiece_viga"

    @property
    def es_cimentacion(self) -> bool:
        """Bloques que obligan a la doble firma (geotecnista) en la hoja donde quedan."""
        return self in (
            TipoBloque.PLANTA_CIMENTACION,
            TipoBloque.RESERVA_COLUMNAS,
            TipoBloque.DESPIECE_ZAPATA,
            TipoBloque.DESPIECE_VCIM,
            TipoBloque.DESPIECE_COLUMNA,
        )

    @property
    def contenido_rotulo(self) -> str:
        return {
            TipoBloque.PLANTA_CIMENTACION: "PLANTA DE CIMENTACION",
            TipoBloque.RESERVA_COLUMNAS: "DESPIECE DE COLUMNAS",
            TipoBloque.DESPIECE_ZAPATA: "DESPIECE DE CIMENTACION",
            TipoBloque.DESPIECE_VCIM: "DESPIECE DE VIGAS DE CIMENTACION",
            TipoBloque.DESPIECE_COLUMNA: "DESPIECE DE COLUMNAS",
            TipoBloque.DESPIECE_ESCALERA: "DESPIECE DE ESCALERA",
            TipoBloque.CUADRO_ESPECIFICACIONES: "PARAMETROS DE DISEÑO",
            TipoBloque.PLANTA_PISO: "PLANTA ESTRUCTURAL",
            TipoBloque.DESPIECE_VIGA: "DESPIECE DE VIGAS",
        }[self]
