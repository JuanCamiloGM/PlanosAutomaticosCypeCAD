from dataclasses import dataclass

from planos.core.modelos.caja import Caja


@dataclass(frozen=True)
class DespieceEscalera:
    """Una escalera tal como la detalla CYPE: secciones, barras y tabla de características."""

    titulo: str  # "Escalera 1"
    ids: tuple[str, ...]
    caja: Caja
