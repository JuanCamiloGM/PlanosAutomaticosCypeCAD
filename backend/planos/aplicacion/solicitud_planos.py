from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.numeracion_ejes import NumeracionEjes
from planos.core.modelos.parametros_placa import ParametrosPlaca


@dataclass(frozen=True)
class SolicitudPlanos:
    """Todo lo que el usuario confirmó para generar los planos de un proyecto."""

    carpeta: str
    datos: DatosProyecto
    numeracion: NumeracionEjes
    placas: dict[str, ParametrosPlaca] = field(default_factory=dict)
    respuestas: dict[str, str] = field(default_factory=dict)  # clave de decisión -> opción elegida
    carpeta_salida: str = ""  # vacía = <proyecto>/PLANOS-IA/<fecha>
