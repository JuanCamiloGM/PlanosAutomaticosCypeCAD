from __future__ import annotations
from dataclasses import dataclass, field
from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto


@dataclass
class GrupoEtiquetado:
    etiqueta: str
    ancla: Punto
    ids: list[str] = field(default_factory=list)
    caja: Caja | None = None
