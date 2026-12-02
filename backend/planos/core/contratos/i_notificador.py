from abc import ABC, abstractmethod

from planos.core.modelos.evento_progreso import EventoProgreso


class INotificador(ABC):
    """Recibe los eventos de avance (la interfaz los muestra en vivo)."""

    @abstractmethod
    def publicar(self, evento: EventoProgreso) -> None: ...
