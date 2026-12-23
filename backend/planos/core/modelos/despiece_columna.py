from dataclasses import dataclass

from planos.core.modelos.caja import Caja
from planos.core.modelos.seccion_columna import SeccionColumna


@dataclass(frozen=True)
class DespieceColumna:
    """El recuadro de una columna (o de varias iguales) que exporta CYPE, separado en sus partes."""

    etiqueta: str
    nombres: tuple[str, ...]
    ids_vista: tuple[str, ...]  # vista YY: alzado, estribos acotados y despiece de barras
    ids_cotas_nivel: tuple[str, ...]
    ids_nombres_nivel: tuple[str, ...]
    secciones: tuple[SeccionColumna, ...]
    caja: Caja
    caja_vista: Caja
    caja_cuerpo: Caja  # el concreto de la vista YY
    x_eje_omitido: float  # centro de la vista XX, que lleva las marcas de corte
    y_base: float  # nivel más bajo (fundación)
    separaciones_alzado: tuple[str, ...] = ()  # de estribos, p. ej. ("c/6", "c/8")
    niveles_distintos: tuple[str, ...] = ()  # el nombre del nivel y su cota no dicen lo mismo

    @property
    def x_eje_vista(self) -> float:
        return self.caja_cuerpo.centro.x
