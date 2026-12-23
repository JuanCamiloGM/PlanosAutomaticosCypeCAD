from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.separador_seccion import SeparadorSeccion
from planos.core.tipos.origen_entidad import OrigenEntidad
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaSeccionesEnteras(IReglaVerificable):
    """INT-04: todo lo de una sección (contorno, barras, estribos, textos) se movió junto. La
    integridad entidad por entidad no lo ve: cada pieza puede estar intacta y fuera de su sitio."""

    id = "INT-04"
    TOL = 1e-4

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        trazas = {t.id_salida: t.transformacion for t in ctx.salida.trazabilidad() if t.origen is OrigenEntidad.CYPE}
        separador = SeparadorSeccion(ctx.configuracion.cype)
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.DESPIECE_VIGA, TipoBloque.DESPIECE_VCIM):
            partes = separador.separar(ctx.salida.entidades(ids=b.ids))
            if partes is None or not partes[1]:
                continue
            revisados += 1
            movs = [trazas[e.id] for e in partes[1] if e.id in trazas]
            r = movs[0]
            corridas = [m for m in movs if max(abs(m.c - r.c), abs(m.f - r.f), abs(m.e - r.e)) > self.TOL]
            if corridas:
                fallas.append(f"'{b.etiqueta}': {len(corridas)} de {len(movs)} entidades de la sección quedaron corridas")
        return ResultadoRegla.de(fallas, revisados)
