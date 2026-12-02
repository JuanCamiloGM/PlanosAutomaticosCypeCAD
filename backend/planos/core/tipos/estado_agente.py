from enum import Enum


class EstadoAgente(Enum):
    """Estado de ejecución de un agente."""

    PENDIENTE = "pendiente"
    EJECUTANDO = "ejecutando"
    OK = "ok"
    CON_AVISOS = "con_avisos"
    OMITIDO = "omitido"
    ERROR = "error"

    @property
    def terminado(self) -> bool:
        return self not in (EstadoAgente.PENDIENTE, EstadoAgente.EJECUTANDO)
