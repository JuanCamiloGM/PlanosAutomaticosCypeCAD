from dataclasses import dataclass

from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.origen_entidad import OrigenEntidad


@dataclass(frozen=True)
class RegistroTraza:
    """De dónde viene cada entidad del dibujo de salida y qué le pasó.

    transformacion: movimiento rígido acumulado desde el original de CYPE.
    estirada: la línea cambió de largo por un estiramiento (STRETCH); solo se permite en
              líneas verticales de referencia y conserva su posición horizontal.
    paso: agente que la creó o la importó (permite revertir el trabajo de un agente).
    """

    id_salida: str
    origen: OrigenEntidad
    autor: str
    fuente: str = ""
    id_origen: str = ""
    transformacion: Transformacion = Transformacion()
    estirada: bool = False
    paso: str = ""
