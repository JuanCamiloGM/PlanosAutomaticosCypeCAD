from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.reporte_final import ReporteFinal
from planos.infraestructura.progreso.notificador_memoria import NotificadorMemoria


@dataclass
class Trabajo:
    """Una generación en curso o terminada."""

    id: str
    carpeta: str
    notificador: NotificadorMemoria = field(default_factory=NotificadorMemoria)
    terminado: bool = False
    reporte: ReporteFinal | None = None
    error: str = ""
