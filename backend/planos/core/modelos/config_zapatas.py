from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigZapatas:
    """Parámetros del agente de zapatas."""

    patron_achurado: str = "AR-CONC"
    escala_achurado: float = 0.003
    tolerancia_colinealidad: float = 0.002
    tolerancia_agrupacion: float = 0.05
    tolerancia_cuadrada: float = 0.005
    desfase_cota: float = 0.3
