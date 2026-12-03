from dataclasses import dataclass

from planos.core.modelos.analisis_proyecto import AnalisisProyecto
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion


@dataclass
class SesionAnalisis:
    """Un análisis hecho: lo que se muestra al usuario y el inventario que reutiliza la generación."""

    analisis: AnalisisProyecto
    ctx: ContextoEjecucion
