from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.origen_entidad import OrigenEntidad
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaAchuradosPorCapa(IReglaVerificable):
    """CAP-02: los achurados que dibuja el programa toman el color de su capa (PorCapa)."""

    id = "CAP-02"
    POR_CAPA = 256

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        propias = {t.id_salida for t in ctx.salida.trazabilidad() if t.origen is OrigenEntidad.AGENTE}
        achurados = [e for e in ctx.salida.entidades(ids=propias) if e.tipo is TipoEntidad.ACHURADO]
        malos = [e for e in achurados if e.color != self.POR_CAPA]
        fallas = [f"{len(malos)} achurados con color fijo (capas {sorted({e.capa for e in malos})})"] if malos else []
        return ResultadoRegla.de(fallas, len(achurados))
