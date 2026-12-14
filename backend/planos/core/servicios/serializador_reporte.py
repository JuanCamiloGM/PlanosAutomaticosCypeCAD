from __future__ import annotations

from planos.core.modelos.reporte_final import ReporteFinal


class SerializadorReporte:
    """Convierte el reporte en un diccionario simple (JSON, API e interfaz usan lo mismo)."""

    def a_dict(self, r: ReporteFinal) -> dict:
        return {
            "codigo_proyecto": r.codigo_proyecto,
            "carpeta_proyecto": r.carpeta_proyecto,
            "inicio": r.inicio,
            "fin": r.fin,
            "integridad_ok": r.integridad_ok,
            "entregable": r.entregable,
            "reglas": r.reglas,
            "total_errores": r.total_errores,
            "total_avisos": r.total_avisos,
            "metricas": r.metricas,
            "hojas": r.hojas,
            "archivos": r.archivos,
            "agentes": [
                {
                    "agente": a.agente,
                    "descripcion": a.descripcion,
                    "estado": a.estado.value,
                    "duracion_s": a.duracion_s,
                    "metricas": a.metricas,
                    "hallazgos": [
                        {"severidad": h.severidad.value, "mensaje": h.mensaje, "detalle": h.detalle}
                        for h in a.hallazgos
                    ],
                }
                for a in r.resultados
            ],
        }
