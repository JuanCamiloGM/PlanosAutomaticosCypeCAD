from __future__ import annotations

from planos.core.contratos.i_escritor_reporte import IEscritorReporte
from planos.core.modelos.reporte_final import ReporteFinal


class EscritorReporteCompuesto(IEscritorReporte):
    """Escribe el reporte en todos los formatos configurados."""

    def __init__(self, escritores: list[IEscritorReporte]) -> None:
        self._escritores = escritores

    def escribir(self, reporte: ReporteFinal, carpeta: str) -> list[str]:
        rutas: list[str] = []
        for e in self._escritores:
            rutas += e.escribir(reporte, carpeta)
        return rutas
