from dataclasses import dataclass

from planos.core.modelos.despiece_columna import DespieceColumna


@dataclass(frozen=True)
class DespieceExportado:
    """El despiece de columna que va al plano: de qué DWG sale y para qué columnas vale."""

    fuente: str
    marco: str
    despiece: DespieceColumna
    nombres: tuple[str, ...]  # sin las que tienen un despiece más reciente en otro DWG
