from dataclasses import dataclass

from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.origen_entidad import OrigenEntidad


@dataclass(frozen=True)
class RegistroTraza:
    """De dónde viene cada entidad del dibujo de salida y qué transformación acumulada tiene."""

    id_salida: str
    origen: OrigenEntidad
    autor: str
    fuente: str = ""
    id_origen: str = ""
    transformacion: Transformacion = Transformacion()
