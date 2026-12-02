from __future__ import annotations

import json
import os

from planos.core.contratos.i_escritor_reporte import IEscritorReporte
from planos.core.modelos.reporte_final import ReporteFinal
from planos.infraestructura.reporte.serializador_reporte import SerializadorReporte


class EscritorReporteJson(IEscritorReporte):
    """reporte.json: el reporte completo, legible por máquina."""

    def escribir(self, reporte: ReporteFinal, carpeta: str) -> list[str]:
        ruta = os.path.join(carpeta, "reporte.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(SerializadorReporte().a_dict(reporte), f, ensure_ascii=False, indent=2)
        return [ruta]
