from dataclasses import dataclass


@dataclass(frozen=True)
class DefEstiloTexto:
    """Estilo de texto (nombre, fuente, altura fija; 0 = variable)."""

    nombre: str
    fuente: str
    altura: float = 0.0
    factor_ancho: float = 1.0
