from dataclasses import dataclass

from planos.core.tipos.orientacion import Orientacion


@dataclass(frozen=True)
class Eje:
    """Eje estructural. VERTICAL = recta x = coordenada; HORIZONTAL = recta y = coordenada."""

    nombre: str
    orientacion: Orientacion
    coordenada: float
    columnas: int
