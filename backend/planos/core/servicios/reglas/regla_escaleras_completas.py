from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.entidades_llevadas import EntidadesLlevadas
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.servicios.separador_escaleras import SeparadorEscaleras
from planos.core.tipos.tipo_marco import TipoMarco


class ReglaEscalerasCompletas(IReglaVerificable):
    """ESC-01: cada escalera que exportó CYPE está entera en el plano."""

    id = "ESC-01"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        marcos, _ = SelectorFuentes().elegir(ctx.fuentes, TipoMarco.ESCALERA)
        separador, llevadas = SeparadorEscaleras(ctx.configuracion.cype), EntidadesLlevadas(ctx)
        fallas, revisados = [], 0
        for m in marcos:
            escaleras, problemas = separador.separar(ctx.documentos_fuente[m.fuente].entidades(ids=m.ids))
            fallas += [f"{m.clave}: {p}" for p in problemas]
            revisados += len(escaleras) + len(problemas)
            for e in escaleras:
                if n := llevadas.faltantes(m.fuente, e.ids):
                    fallas.append(f"{e.titulo} ({m.clave}): faltan {n} de {len(e.ids)} entidades")
        return ResultadoRegla.de(fallas, revisados)
