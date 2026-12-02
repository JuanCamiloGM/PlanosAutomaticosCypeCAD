from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigEjes:
    """Parámetros de ejes (medidos en las entregas EST-0377/0381)."""

    tolerancia_agrupacion: float = 0.06
    radio_burbuja: float = 0.25
    altura_texto: float = 0.25
    estilo_texto: str = "50-24"
    prolongacion: float = 1.2
    separacion_cota: float = 0.45
    numeros_de_abajo_hacia_arriba: bool = True
    min_columnas: int = 1
