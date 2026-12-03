from abc import abstractmethod

from planos.core.contratos.i_notificador import INotificador
from planos.core.modelos.evento_progreso import EventoProgreso


class IRegistroProgreso(INotificador):
    """Notificador que además guarda los eventos para consultarlos después (la interfaz web)."""

    @abstractmethod
    def eventos(self, desde: int = 0) -> list[EventoProgreso]: ...
