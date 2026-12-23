from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.despiece_exportado import DespieceExportado
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.entidades_llevadas import EntidadesLlevadas
from planos.core.servicios.selector_despieces_columna import SelectorDespiecesColumna


class ReglaColumnasCompletas(IReglaVerificable):
    """COL-02: el despiece de cada columna está entero: todo el alzado y las barras, los niveles y
    una sección por cada armado distinto que exportó CYPE."""

    id = "COL-02"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        elegidos, _, problemas = SelectorDespiecesColumna(ctx.configuracion.cype).elegir(ctx.fuentes, ctx.documentos_fuente)
        llevadas = EntidadesLlevadas(ctx)
        fallas = list(problemas)
        for x in elegidos:
            fallas += [f"{'='.join(x.nombres)}: {f}" for f in self._columna(x, llevadas)]
        return ResultadoRegla.de(fallas, len(elegidos) + len(problemas))

    @staticmethod
    def _columna(x: DespieceExportado, llevadas: EntidadesLlevadas) -> list[str]:
        d, fallas = x.despiece, []
        if n := llevadas.faltantes(x.fuente, d.ids_vista):
            fallas.append(f"faltan {n} entidades del alzado o de las barras")
        if n := llevadas.faltantes(x.fuente, d.ids_cotas_nivel):
            fallas.append(f"faltan {n} entidades de los niveles")
        presentes = [s for s in d.secciones if llevadas.faltantes(x.fuente, s.ids) == 0]
        ausentes = {s.firma for s in d.secciones} - {s.firma for s in presentes}
        fallas += [f"falta la sección con {', '.join(f)}" for f in sorted(ausentes)]
        if len({s.firma for s in d.secciones}) > 1:
            fallas += [f"la sección {s.letra} no tiene su título o su marca de corte" for s in presentes
                       if llevadas.faltantes(x.fuente, s.ids_titulo + s.ids_marca)]
        if d.niveles_distintos and llevadas.faltantes(x.fuente, d.ids_nombres_nivel):
            fallas.append("los nombres de nivel no coinciden con las cotas y no están en el plano")
        return fallas
