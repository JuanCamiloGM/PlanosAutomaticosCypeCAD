from dataclasses import dataclass, field

from planos.core.modelos.marco import Marco


@dataclass(frozen=True)
class FuenteCype:
    """Un DWG exportado por CYPE, ya convertido a una copia DXF de trabajo."""

    nombre: str
    ruta_original: str
    ruta_copia_dxf: str
    fecha_modificacion: float
    marcos: tuple[Marco, ...] = field(default_factory=tuple)
