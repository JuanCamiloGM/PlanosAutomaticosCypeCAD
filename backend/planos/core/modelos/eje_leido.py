from dataclasses import dataclass, field

from planos.core.tipos.orientacion import Orientacion


@dataclass
class EjeLeido:
    """Un eje tal como quedó en el dibujo: su recta y los nombres de sus burbujas."""

    orientacion: Orientacion
    coordenada: float
    nombres: list[str] = field(default_factory=list)
