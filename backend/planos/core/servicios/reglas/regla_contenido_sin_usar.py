from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaContenidoSinUsar(IReglaVerificable):
    """COM-02: avisa del contenido que CYPE exportó y que el programa aún no lleva al plano."""

    id = "COM-02"
    CONTENIDOS = {
        "despiece de columnas": "PILCP_ARM_LONG_REFERENCIA",
        "despiece de escaleras": "ESC_BARRAS_ARMADURA_LONGITUDINAL",
        "cuadro de cargas a cimentación": "CARGCIM",
    }

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        en_plano = ctx.salida.capas_presentes()
        exportadas = {c for d in ctx.documentos_fuente.values() for c in d.capas_presentes()}
        fallas = [f"CYPE exportó {n} y no está en el plano" for n, c in self.CONTENIDOS.items() if c in exportadas and c not in en_plano]
        return ResultadoRegla.de(fallas, len(self.CONTENIDOS))
