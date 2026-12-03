from __future__ import annotations
from dataclasses import dataclass, field
from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto


@dataclass
class GrupoEtiquetado:
    """Entidades de un despiece reunidas alrededor de su etiqueta (p. ej. 'Pórtico 3')."""

    etiqueta: str
    ancla: Punto
    ids: list[str] = field(default_factory=list)
    caja: Caja | None = None
