from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.decision import Decision


@dataclass
class ExpedienteProyecto:
    """Todo lo que el analista necesita saber de un proyecto: hechos, no opiniones."""

    codigo: str
    fuentes: list[dict]
    niveles: list[dict]
    avisos: list[str]
    decisiones: list[Decision]
    imagenes: list[tuple[str, bytes]] = field(default_factory=list)  # (descripción, PNG)
