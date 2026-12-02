from dataclasses import dataclass, field

from planos.core.modelos.caja import Caja
from planos.core.tipos.tipo_marco import TipoMarco


@dataclass(frozen=True)
class Marco:
    """Un marco (hoja) del DWG exportado por CYPE, con las entidades que contiene."""

    fuente: str
    indice: int
    caja: Caja
    tipo: TipoMarco
    titulo: str
    ids: tuple[str, ...]
    nombres_vigas: tuple[str, ...] = field(default_factory=tuple)

    @property
    def clave(self) -> str:
        return f"{self.fuente}#{self.indice}"
