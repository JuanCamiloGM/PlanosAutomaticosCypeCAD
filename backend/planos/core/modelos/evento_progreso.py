from dataclasses import dataclass

from planos.core.tipos.estado_agente import EstadoAgente


@dataclass(frozen=True)
class EventoProgreso:
    """Notificación de avance que consume la interfaz."""

    agente: str
    estado: EstadoAgente
    mensaje: str
    paso: int
    total: int
