from dataclasses import dataclass, field

from planos.core.modelos.dictamen_analista import DictamenAnalista
from planos.core.modelos.losa_cype import LosaCype
from planos.core.modelos.proyecto_localizado import ProyectoLocalizado


@dataclass
class AnalisisProyecto:
    """Lo que la interfaz necesita para preguntar al usuario antes de generar."""

    proyecto: ProyectoLocalizado
    fuentes: list[dict] = field(default_factory=list)
    niveles: list[str] = field(default_factory=list)
    losas: dict[str, LosaCype] = field(default_factory=dict)
    avisos: list[str] = field(default_factory=list)
    dictamen: DictamenAnalista | None = None
