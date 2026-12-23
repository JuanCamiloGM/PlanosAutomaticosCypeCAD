from __future__ import annotations

from collections import Counter

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaCotasDespieceZapata(IReglaVerificable):
    """CIM-07: cada despiece de zapata conserva SUS cotas de CYPE (ancho, largo y alto). Si a uno le
    sobra una cota y a otro le falta, una quedó en la zapata vecina."""

    id = "CIM-07"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        bloques = [b for b in ctx.bloques_de(TipoBloque.DESPIECE_ZAPATA) if b.ids]
        cuentas = {
            b.etiqueta: sum(1 for e in ctx.salida.entidades(ids=b.ids) if e.tipo is TipoEntidad.COTA) for b in bloques
        }
        if not cuentas:
            return ResultadoRegla.de([], 0)
        normal = Counter(cuentas.values()).most_common(1)[0][0]
        fallas = [f"{n}: {c} cotas (los demás despieces tienen {normal})" for n, c in cuentas.items() if c != normal]
        return ResultadoRegla.de(fallas, len(bloques))
