from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.tipos.estado_regla import EstadoRegla


@dataclass
class ResultadoRegla:
    """Lo que encontró la verificación de una regla. `detalles` dice dónde falla (para corregir)."""

    estado: EstadoRegla
    detalles: list[str] = field(default_factory=list)
    revisados: int = 0  # cuántos elementos se revisaron (zapatas, viguetas, hojas...)

    @staticmethod
    def de(fallas: list[str], revisados: int) -> ResultadoRegla:
        if revisados == 0:
            return ResultadoRegla(EstadoRegla.NO_APLICA)
        return ResultadoRegla(EstadoRegla.FALLA if fallas else EstadoRegla.CUMPLE, fallas, revisados)
