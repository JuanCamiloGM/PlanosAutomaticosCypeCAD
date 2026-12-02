from dataclasses import dataclass

from planos.core.modelos.caja import Caja
from planos.core.tipos.forma_zapata import FormaZapata


@dataclass(frozen=True)
class Zapata:
    """Zapata reconstruida a partir de los segmentos de contorno de CYPE."""

    etiqueta: str
    caja: Caja
    forma: FormaZapata
    ids_contorno: tuple[str, ...]
