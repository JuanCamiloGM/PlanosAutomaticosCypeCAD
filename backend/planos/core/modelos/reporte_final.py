from dataclasses import dataclass, field

from planos.core.modelos.resultado_agente import ResultadoAgente


@dataclass
class ReporteFinal:
    """Resumen de una corrida completa."""

    codigo_proyecto: str
    carpeta_proyecto: str
    inicio: str
    fin: str = ""
    resultados: list[ResultadoAgente] = field(default_factory=list)
    hojas: list[dict] = field(default_factory=list)
    archivos: list[str] = field(default_factory=list)
    integridad_ok: bool = False
    metricas: dict[str, float | int | str] = field(default_factory=dict)
    reglas: list[dict] = field(default_factory=list)  # resultado de cada regla acordada
    entregable: bool = False  # ninguna regla de severidad error falla

    @property
    def total_errores(self) -> int:
        return sum(1 for r in self.resultados for h in r.hallazgos if h.severidad.peso >= 2)

    @property
    def total_avisos(self) -> int:
        return sum(1 for r in self.resultados for h in r.hallazgos if h.severidad.peso == 1)
