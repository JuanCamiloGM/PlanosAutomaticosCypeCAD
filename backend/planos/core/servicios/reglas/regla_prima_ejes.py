from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.ejes_dibujados import EjesDibujados
from planos.core.tipos.orientacion import Orientacion


class ReglaPrimaEjes(IReglaVerificable):
    """EJE-03: un eje a menos de la distancia de prima (1 m) del anterior lleva prima (1, 1');
    a más distancia no la lleva."""

    id = "EJE-03"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = EjesDibujados()
        dist = ctx.configuracion.ejes.distancia_prima
        fallas, revisados = [], 0
        for b in lector.plantas(ctx):
            ejes, _ = lector.leer(ctx, b)
            for orient in Orientacion:
                familia = sorted((e for e in ejes if e.orientacion is orient and e.nombres), key=lambda e: e.coordenada)
                revisados += len(familia)
                for a, c in zip(familia, familia[1:]):
                    na, nc = a.nombres[0], c.nombres[0]
                    cerca = c.coordenada - a.coordenada < dist - 1e-6
                    prima = na.endswith("'") or nc.endswith("'")
                    if cerca and not prima:
                        fallas.append(f"{b.etiqueta}: {na} y {nc} están a {c.coordenada - a.coordenada:.2f} m y ninguno lleva prima")
                    if not cerca and prima and na.rstrip("'") == nc.rstrip("'"):
                        fallas.append(f"{b.etiqueta}: {na} y {nc} llevan prima estando a {c.coordenada - a.coordenada:.2f} m")
        return ResultadoRegla.de(fallas, revisados)
