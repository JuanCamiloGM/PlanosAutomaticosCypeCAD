from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigTitulos:
    """Títulos de planta, igual que en las entregas: MTEXT centrado, 3 renglones."""

    estilo: str = "50-16"
    altura_planta: float = 0.25
    altura_cimentacion: float = 0.15
    factor_espaciado: float = 0.9
    separacion_debajo: float = 1.0
