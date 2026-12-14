from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.ejes_dibujados import EjesDibujados
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaEjePorColumna(IReglaVerificable):
    """EJE-01: por cada columna pasa un eje vertical y uno horizontal."""

    id = "EJE-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = EjesDibujados()
        capa_col = ctx.configuracion.cype.capa_columna
        fallas, revisados = [], 0
        for b in lector.plantas(ctx):
            ejes, ents = lector.leer(ctx, b)
            xs = [e.coordenada for e in ejes if e.orientacion is Orientacion.VERTICAL]
            ys = [e.coordenada for e in ejes if e.orientacion is Orientacion.HORIZONTAL]
            columnas = [e.caja for e in ents if e.capa == capa_col and e.caja and e.tipo in (TipoEntidad.POLILINEA, TipoEntidad.CIRCULO)]
            revisados += len(columnas)
            sin = [c for c in columnas
                   if not any(c.xmin - 0.01 <= x <= c.xmax + 0.01 for x in xs) or not any(c.ymin - 0.01 <= y <= c.ymax + 0.01 for y in ys)]
            if sin:
                fallas.append(f"{b.etiqueta}: {len(sin)} columnas sin eje en alguna dirección")
        return ResultadoRegla.de(fallas, revisados)
