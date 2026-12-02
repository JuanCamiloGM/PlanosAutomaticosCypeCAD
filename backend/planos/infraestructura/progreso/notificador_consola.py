from planos.core.contratos.i_notificador import INotificador
from planos.core.modelos.evento_progreso import EventoProgreso


class NotificadorConsola(INotificador):
    """Imprime el avance (uso desde línea de comandos)."""

    def publicar(self, evento: EventoProgreso) -> None:
        print(f"[{evento.paso}/{evento.total}] {evento.agente}: {evento.estado.value} - {evento.mensaje}", flush=True)
