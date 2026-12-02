from enum import Enum


class TipoMarco(Enum):
    """Clasificación de cada marco (hoja) que exporta CYPECAD, deducida por su contenido."""

    PLANTA_CIMENTACION = "planta_cimentacion"
    PLANTA_VCIM = "planta_vcim"
    DESPIECE_VCIM = "despiece_vcim"
    PLANTA_PISO = "planta_piso"
    DESPIECE_VIGAS = "despiece_vigas"
    COLUMNAS = "columnas"
    ESCALERA = "escalera"
    CARGAS = "cargas"
    DESCONOCIDO = "desconocido"
