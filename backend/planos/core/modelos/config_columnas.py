from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigColumnas:
    """Despiece de columnas como en las entregas (medidas en metros del plano)."""

    estilo: str = "50-11"
    altura_titulo: float = 0.10
    nombres_por_linea: int = 6
    separacion_titulo: float = 0.35  # de la base de la columna a su título
    separacion_secciones: float = 0.45  # del alzado a la sección y entre secciones
    separacion_nombre_nivel: float = 0.05
    paso_marca: float = 0.05  # cuánto se corre una marca de corte en cada intento
    corrimiento_maximo_marca: float = 0.60
