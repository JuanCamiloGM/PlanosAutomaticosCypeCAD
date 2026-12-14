from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.def_regla import DefRegla
from planos.core.modelos.informe_reglas import InformeReglas
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.estado_regla import EstadoRegla


class InspectorReglas:
    """Corre la verificación de cada regla automática del catálogo; las visuales quedan
    marcadas para el orquestador. Si una verificación se cae, cuenta como FALLA (nunca se da
    por buena una regla que no se pudo medir)."""

    def __init__(self, catalogo: dict[str, DefRegla], verificaciones: list[IReglaVerificable]) -> None:
        self._catalogo = catalogo
        self._por_id = {v.id: v for v in verificaciones}

    def faltantes(self) -> list[str]:
        """Reglas automáticas sin verificación (o verificaciones sin regla): deben ser cero."""
        automaticas = {i for i, d in self._catalogo.items() if d.automatica}
        return sorted(automaticas ^ set(self._por_id))

    def inspeccionar(self, ctx: ContextoEjecucion) -> InformeReglas:
        informe = InformeReglas()
        for id_regla, definicion in self._catalogo.items():
            if not definicion.automatica:
                informe.items.append((definicion, ResultadoRegla(EstadoRegla.VISUAL)))
                continue
            verificacion = self._por_id.get(id_regla)
            if verificacion is None:
                informe.items.append((definicion, ResultadoRegla(EstadoRegla.FALLA, ["La regla no tiene verificación"])))
                continue
            try:
                resultado = verificacion.verificar(ctx)
            except Exception as ex:  # noqa: BLE001 - una verificación caída es una regla no comprobada
                resultado = ResultadoRegla(EstadoRegla.FALLA, [f"No se pudo verificar: {type(ex).__name__}: {ex}"])
            informe.items.append((definicion, resultado))
        return informe
