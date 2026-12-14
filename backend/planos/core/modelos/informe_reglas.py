from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.def_regla import DefRegla
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.estado_regla import EstadoRegla
from planos.core.tipos.severidad import Severidad


@dataclass
class InformeReglas:
    """Resultado de todas las reglas del catálogo en una corrida."""

    items: list[tuple[DefRegla, ResultadoRegla]] = field(default_factory=list)

    def con_estado(self, estado: EstadoRegla) -> list[tuple[DefRegla, ResultadoRegla]]:
        return [(d, r) for d, r in self.items if r.estado is estado]

    @property
    def errores(self) -> list[tuple[DefRegla, ResultadoRegla]]:
        return [(d, r) for d, r in self.con_estado(EstadoRegla.FALLA) if d.severidad is Severidad.ERROR]

    @property
    def entregable(self) -> bool:
        return not self.errores
