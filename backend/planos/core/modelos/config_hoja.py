from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigHoja:
    """Geometría de la hoja en el espacio modelo (A1 a escala 1:50, como en las entregas)."""

    ancho_papel: float = 43.0
    alto_papel: float = 30.5
    margen_marco: float = 1.25
    alto_rotulo: float = 2.2
    margen_interno: float = 0.25
    separacion_bloques: float = 0.8
    separacion_vigas: float = 0.3
    separacion_hojas: float = 0.0
    origen_x: float = 0.0
    origen_y: float = 0.0
