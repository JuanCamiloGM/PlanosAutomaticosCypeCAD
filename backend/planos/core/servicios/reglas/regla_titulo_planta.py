from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaTituloPlanta(IReglaVerificable):
    """PLA-01: cada planta tiene su título PLANTA ESTRUCTURAL / nivel / 1:50 con el estilo de la
    plantilla (estilo y altura de config, fondo enmascarado)."""

    id = "PLA-01"
    CAPA = "TITULO"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        cfg = ctx.configuracion.titulos
        plantas = ctx.bloques_de(TipoBloque.PLANTA_PISO)
        fallas = []
        for b in plantas:
            titulos = [e for e in ctx.salida.entidades(ids=b.ids, capas=[self.CAPA]) if e.tipo.es_texto]
            buenos = [
                t for t in titulos
                if "PLANTA" in t.texto_plano.upper() and b.etiqueta in t.texto_plano and "1:50" in t.texto_plano
            ]
            if not buenos:
                fallas.append(f"{b.etiqueta}: sin título PLANTA ESTRUCTURAL / {b.etiqueta} / 1:50")
                continue
            t = buenos[0]
            if t.estilo != cfg.estilo or abs((t.altura or 0) - cfg.altura_planta) > 1e-3 or not t.fondo:
                fallas.append(f"{b.etiqueta}: título con estilo {t.estilo}, altura {t.altura}, fondo {t.fondo} "
                              f"(debe ser {cfg.estilo}, {cfg.altura_planta}, con fondo)")
        return ResultadoRegla.de(fallas, len(plantas))
