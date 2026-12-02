from dataclasses import dataclass, field

from planos.core.modelos.hallazgo import Hallazgo
from planos.core.tipos.estado_agente import EstadoAgente
from planos.core.tipos.severidad import Severidad


@dataclass
class ResultadoAgente:
    """Resultado de la ejecución de un agente."""

    agente: str
    descripcion: str
    estado: EstadoAgente = EstadoAgente.PENDIENTE
    hallazgos: list[Hallazgo] = field(default_factory=list)
    metricas: dict[str, float | int | str] = field(default_factory=dict)
    duracion_s: float = 0.0

    def agregar(self, severidad: Severidad, mensaje: str, detalle: str = "") -> None:
        self.hallazgos.append(Hallazgo(self.agente, severidad, mensaje, detalle))

    def estado_final(self) -> EstadoAgente:
        if any(h.severidad.peso >= Severidad.ERROR.peso for h in self.hallazgos):
            return EstadoAgente.ERROR
        if any(h.severidad is Severidad.AVISO for h in self.hallazgos):
            return EstadoAgente.CON_AVISOS
        return EstadoAgente.OK
