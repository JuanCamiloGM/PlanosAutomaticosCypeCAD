from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.filas_vigas import FilasVigas
from planos.core.servicios.separador_seccion import SeparadorSeccion


class ReglaFilasAlineadas(IReglaVerificable):
    """VIG-03: en cada fila de despieces las vigas están a la misma altura y, con el STRETCH,
    también el borde de arriba (burbujas de ejes) y el de abajo (cotas) del alzado. Las
    secciones transversales de al lado no cuentan."""

    id = "VIG-03"
    TOL = 0.02

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for fila in FilasVigas().filas(ctx):
            if len(fila) < 2:
                continue
            revisados += len(fila)
            alzados = {b.id: self._alzado(ctx, b.ids) for b, _, _ in fila}
            arriba = max(c.ymax for c in alzados.values())
            abajo = min(c.ymin for c in alzados.values())
            hoja = ctx.hojas[fila[0][0].hoja].nombre
            desiguales = [b.etiqueta.split(" (")[0] for b, _, _ in fila
                          if arriba - alzados[b.id].ymax > self.TOL or alzados[b.id].ymin - abajo > self.TOL]
            if desiguales:
                fallas.append(f"{hoja}: no quedaron a la altura de su fila: {', '.join(desiguales)}")
        return ResultadoRegla.de(fallas, revisados)

    @staticmethod
    def _alzado(ctx: ContextoEjecucion, ids: list[str]) -> Caja:
        ents = ctx.salida.entidades(ids=ids)
        partes = SeparadorSeccion(ctx.configuracion.cype).separar(ents)
        return Caja.union(e.caja for e in (partes[0] if partes else ents) if e.caja is not None)
