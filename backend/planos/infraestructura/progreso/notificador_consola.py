from __future__ import annotations

import sys
from typing import TextIO

from planos.core.contratos.i_notificador import INotificador
from planos.core.modelos.evento_progreso import EventoProgreso


class NotificadorConsola(INotificador):
    """Escribe el avance en una consola. La línea de comandos usa la salida de errores para
    que la salida normal quede solo con el resultado en JSON."""

    def __init__(self, destino: TextIO | None = None) -> None:
        self._destino = destino or sys.stdout

    def publicar(self, evento: EventoProgreso) -> None:
        print(
            f"[{evento.paso}/{evento.total}] {evento.agente}: {evento.estado.value} - {evento.mensaje}",
            file=self._destino,
            flush=True,
        )
