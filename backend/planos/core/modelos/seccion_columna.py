from dataclasses import dataclass

from planos.core.modelos.caja import Caja


@dataclass(frozen=True)
class SeccionColumna:
    """Una sección transversal ("Sección B-B") del despiece de una columna.

    'firma' describe el refuerzo sin la separación de estribos (que ya está acotada en el
    alzado): dos secciones con la misma firma muestran lo mismo."""

    letra: str
    ids: tuple[str, ...]  # sin el título
    ids_titulo: tuple[str, ...]
    ids_marca: tuple[str, ...]  # marcas de corte sobre el alzado
    caja: Caja
    y_corte: float
    firma: tuple[str, ...]
    separacion: str  # p. ej. "c/8"
    firma_sin_traslapo: tuple[str, ...]  # descontando las barras repetidas por el traslapo

    @property
    def en_traslapo(self) -> bool:
        return self.firma != self.firma_sin_traslapo
