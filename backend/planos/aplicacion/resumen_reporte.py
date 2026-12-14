from __future__ import annotations

from planos.core.modelos.reporte_final import ReporteFinal


class ResumenReporte:
    """Versión corta del reporte para el orquestador: solo avisos, errores y críticos
    (lo informativo queda en reporte.html y reporte.json)."""

    def a_dict(self, r: ReporteFinal) -> dict:
        return {
            "codigo_proyecto": r.codigo_proyecto,
            "integridad_ok": r.integridad_ok,
            "entregable": r.entregable,
            "reglas_fallan": [x for x in r.reglas if x["estado"] == "falla"],
            "reglas_visuales": [{"id": x["id"], "titulo": x["titulo"]} for x in r.reglas if x["estado"] == "visual"],
            "reglas_cumplen": [x["id"] for x in r.reglas if x["estado"] == "cumple"],
            "total_errores": r.total_errores,
            "total_avisos": r.total_avisos,
            "hojas": r.hojas,
            "archivos": r.archivos,
            "metricas": r.metricas,
            "agentes": [
                {
                    "agente": a.agente,
                    "estado": a.estado.value,
                    "hallazgos": [
                        {"severidad": h.severidad.value, "mensaje": h.mensaje, "detalle": h.detalle[:400]}
                        for h in a.hallazgos
                        if h.severidad.peso >= 1
                    ],
                }
                for a in r.resultados
            ],
        }
