from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.ejes_dibujados import EjesDibujados
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaCotasEjes(IReglaVerificable):
    """EJE-05: hay una cota con el estilo de ejes entre cada par de ejes consecutivos."""

    id = "EJE-05"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = EjesDibujados()
        estilo = ctx.configuracion.cota_ejes
        fallas, revisados = [], 0
        for b in lector.plantas(ctx):
            ejes, ents = lector.leer(ctx, b)
            cotas = [e for e in ents if e.tipo is TipoEntidad.COTA and e.estilo == estilo and len(e.puntos) >= 3]
            for orient in Orientacion:
                coords = sorted({round(e.coordenada, 4) for e in ejes if e.orientacion is orient})
                vertical = orient is Orientacion.VERTICAL
                for a, c in zip(coords, coords[1:]):
                    revisados += 1
                    ok = any(
                        abs(sorted((q.puntos[1].x, q.puntos[2].x) if vertical else (q.puntos[1].y, q.puntos[2].y))[0] - a) < 0.005
                        and abs(sorted((q.puntos[1].x, q.puntos[2].x) if vertical else (q.puntos[1].y, q.puntos[2].y))[1] - c) < 0.005
                        for q in cotas
                    )
                    if not ok:
                        fallas.append(f"{b.etiqueta}: falta la cota entre ejes {orient.value}es {a:.2f} y {c:.2f}")
        return ResultadoRegla.de(fallas, revisados)
