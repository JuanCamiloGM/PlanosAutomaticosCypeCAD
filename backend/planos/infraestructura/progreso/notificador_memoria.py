from __future__ import annotations

import threading

from planos.core.contratos.i_registro_progreso import IRegistroProgreso
from planos.core.modelos.evento_progreso import EventoProgreso


class NotificadorMemoria(IRegistroProgreso):
    """Guarda los eventos en memoria (la API los entrega a la interfaz por consulta)."""

    def __init__(self) -> None:
        self._eventos: list[EventoProgreso] = []
        self._candado = threading.Lock()

    def publicar(self, evento: EventoProgreso) -> None:
        with self._candado:
            self._eventos.append(evento)

    def eventos(self, desde: int = 0) -> list[EventoProgreso]:
        with self._candado:
            return list(self._eventos[desde:])
