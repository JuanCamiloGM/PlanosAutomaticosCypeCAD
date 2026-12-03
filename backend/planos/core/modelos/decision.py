from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.opcion_decision import OpcionDecision
from planos.core.tipos.origen_decision import OrigenDecision
from planos.core.tipos.tipo_decision import TipoDecision


@dataclass(frozen=True)
class Decision:
    """Pregunta de criterio para el usuario, con la opción recomendada y por qué."""

    clave: str
    tipo: TipoDecision
    pregunta: str
    contexto: str
    opciones: tuple[OpcionDecision, ...]
    recomendada: str
    justificacion: str
    origen_recomendacion: OrigenDecision = OrigenDecision.REGLA
    confianza: str = ""
    evidencia: tuple[str, ...] = field(default_factory=tuple)

    def opcion(self, id_opcion: str) -> OpcionDecision | None:
        return next((o for o in self.opciones if o.id == id_opcion), None)

    def con_recomendacion(
        self, id_opcion: str, justificacion: str, origen: OrigenDecision, confianza: str
    ) -> Decision:
        return Decision(
            self.clave, self.tipo, self.pregunta, self.contexto, self.opciones, id_opcion,
            justificacion, origen, confianza, self.evidencia,
        )
