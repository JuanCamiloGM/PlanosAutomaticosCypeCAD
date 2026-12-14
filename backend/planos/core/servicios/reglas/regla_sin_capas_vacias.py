from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaSinCapasVacias(IReglaVerificable):
    """CAP-03: no quedan capas sin entidades (basura)."""

    id = "CAP-03"
    FIJAS = ("0", "Defpoints")

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        capas = ctx.salida.propiedades_capas()
        usadas = ctx.salida.capas_presentes()
        vacias = sorted(n for n in capas if n not in usadas and n not in self.FIJAS)
        return ResultadoRegla.de([f"Capas vacías: {vacias}"] if vacias else [], len(capas))
