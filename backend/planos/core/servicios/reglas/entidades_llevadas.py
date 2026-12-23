from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.tipos.origen_entidad import OrigenEntidad


class EntidadesLlevadas:
    """Qué entidades de cada DWG de CYPE quedaron de verdad en el dibujo final."""

    def __init__(self, ctx: ContextoEjecucion) -> None:
        presentes = {e.id for e in ctx.salida.entidades()}
        self._llevadas = {(t.fuente, t.id_origen) for t in ctx.salida.trazabilidad()
                          if t.origen is OrigenEntidad.CYPE and t.id_salida in presentes}

    def faltantes(self, fuente: str, ids: tuple[str, ...]) -> int:
        return sum((fuente, i) not in self._llevadas for i in ids)
