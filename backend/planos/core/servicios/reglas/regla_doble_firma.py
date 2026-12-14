from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla


class ReglaDobleFirma(IReglaVerificable):
    """ROT-02: el geotecnista firma toda hoja con cimentación o despiece de columnas."""

    id = "ROT-02"
    CAPA = "ROTULO"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        nombre = ctx.datos.geotecnista.strip().upper()
        for hoja in ctx.hojas:
            if not hoja.requiere_doble_firma:
                continue
            revisados += 1
            if not nombre:
                fallas.append(f"{hoja.nombre}: lleva cimentación y no hay geotecnista en la solicitud")
                continue
            textos = " ".join(e.texto_plano.upper() for e in ctx.salida.entidades(capas=[self.CAPA], caja=hoja.caja_papel) if e.tipo.es_texto)
            if nombre not in textos:
                fallas.append(f"{hoja.nombre}: lleva cimentación y el rótulo no tiene la firma del geotecnista")
        return ResultadoRegla.de(fallas, revisados)
