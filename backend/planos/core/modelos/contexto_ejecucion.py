from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.configuracion import Configuracion
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.eje import Eje
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.hoja import Hoja
from planos.core.modelos.numeracion_ejes import NumeracionEjes
from planos.core.modelos.parametros_diseno import ParametrosDiseno
from planos.core.modelos.parametros_placa import ParametrosPlaca
from planos.core.modelos.proyecto_localizado import ProyectoLocalizado
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.zapata import Zapata


@dataclass
class ContextoEjecucion:
    """Estado compartido entre agentes durante una corrida. Cada agente lee lo que necesita
    y escribe solo su parte; el orquestador garantiza el orden."""

    proyecto: ProyectoLocalizado
    datos: DatosProyecto
    configuracion: Configuracion
    carpeta_trabajo: str
    carpeta_salida: str
    salida: IDocumentoDibujo
    placas: dict[str, ParametrosPlaca] = field(default_factory=dict)
    numeracion_ejes: NumeracionEjes | None = None
    fuentes: list[FuenteCype] = field(default_factory=list)
    documentos_fuente: dict[str, IDocumentoDibujo] = field(default_factory=dict)
    bloques: list[Bloque] = field(default_factory=list)
    hojas: list[Hoja] = field(default_factory=list)
    zapatas: list[Zapata] = field(default_factory=list)
    ejes_por_bloque: dict[str, list[Eje]] = field(default_factory=dict)
    parametros_diseno: ParametrosDiseno | None = None
    resultados: list[ResultadoAgente] = field(default_factory=list)
    zona_trabajo_x: float = 100000.0

    def bloques_de(self, *tipos) -> list[Bloque]:
        return [b for b in self.bloques if b.tipo in tipos]

    def nueva_zona_trabajo(self, ancho: float) -> float:
        """Reserva una franja libre lejos de las hojas para armar un bloque antes de acomodarlo."""
        x = self.zona_trabajo_x
        self.zona_trabajo_x += ancho + 50.0
        return x
