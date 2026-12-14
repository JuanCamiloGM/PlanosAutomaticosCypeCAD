from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaNumeracionHojas(IReglaVerificable):
    """HOJ-03: el rótulo de la hoja i dice Ei (E1..En, sin saltos ni repetidos)."""

    id = "HOJ-03"
    CAPA = "ROTULO"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas = []
        for i, hoja in enumerate(ctx.hojas, start=1):
            textos = {e.texto_plano.strip() for e in ctx.salida.entidades(capas=[self.CAPA], caja=hoja.caja_papel) if e.tipo.es_texto}
            if f"E{i}" not in textos:
                fallas.append(f"La hoja {i} no tiene el número E{i} en el rótulo")
        return ResultadoRegla.de(fallas, len(ctx.hojas))
