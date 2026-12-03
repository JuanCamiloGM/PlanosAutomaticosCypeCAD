from __future__ import annotations

from dataclasses import dataclass

from planos.core.contratos.i_registro_progreso import IRegistroProgreso
from planos.core.modelos.reporte_final import ReporteFinal


@dataclass
class Trabajo:
    """Una generación en curso o terminada."""

    id: str
    carpeta: str
    notificador: IRegistroProgreso
    terminado: bool = False
    reporte: ReporteFinal | None = None
    error: str = ""
