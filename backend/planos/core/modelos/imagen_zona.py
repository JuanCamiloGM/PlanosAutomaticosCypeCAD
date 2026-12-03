from dataclasses import dataclass

from planos.core.modelos.caja import Caja


@dataclass(frozen=True)
class ImagenZona:
    """Una zona de un dibujo convertida en imagen (hoja completa o recorte)."""

    descripcion: str
    zona: Caja
    png: bytes
    numero: int = 0  # número de hoja (0 = recorte o dibujo completo)
