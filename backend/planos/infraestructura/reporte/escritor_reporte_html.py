from __future__ import annotations

import html
import os
from string import Template

from planos.core.contratos.i_escritor_reporte import IEscritorReporte
from planos.core.modelos.reporte_final import ReporteFinal
from planos.infraestructura.reporte.serializador_reporte import SerializadorReporte


class EscritorReporteHtml(IEscritorReporte):
    """reporte.html: resumen para leer y archivar (plantilla y estilos en archivos aparte)."""

    _CARPETA = os.path.join(os.path.dirname(__file__), "plantillas")

    def escribir(self, reporte: ReporteFinal, carpeta: str) -> list[str]:
        datos = SerializadorReporte().a_dict(reporte)
        with open(os.path.join(self._CARPETA, "reporte.html"), encoding="utf-8") as f:
            plantilla = Template(f.read())
        with open(os.path.join(self._CARPETA, "reporte.css"), encoding="utf-8") as f:
            estilos = f.read()
        e = html.escape
        filas_agentes = "".join(
            f"<tr class='{e(a['estado'])}'><td>{e(a['agente'])}</td><td>{e(a['descripcion'])}</td>"
            f"<td><span class='estado {e(a['estado'])}'>{e(a['estado'])}</span></td><td>{a['duracion_s']} s</td></tr>"
            for a in datos["agentes"]
        )
        hallazgos = "".join(
            f"<li class='{e(h['severidad'])}'><b>{e(a['agente'])}</b> · <span class='sev'>{e(h['severidad'])}</span> "
            f"{e(h['mensaje'])}{'<pre>' + e(h['detalle']) + '</pre>' if h['detalle'] else ''}</li>"
            for a in datos["agentes"]
            for h in sorted(a["hallazgos"], key=lambda h: ["critico", "error", "aviso", "info"].index(h["severidad"]))
        )
        hojas = "".join(
            f"<tr><td>{e(h['nombre'])}</td><td>{e(', '.join(h['contenido']))}</td><td>{'sí' if h['doble_firma'] else 'no'}</td></tr>"
            for h in datos["hojas"]
        )
        archivos = "".join(f"<li>{e(a)}</li>" for a in datos["archivos"])
        contenido = plantilla.substitute(
            estilos=estilos,
            codigo=e(datos["codigo_proyecto"]),
            carpeta=e(datos["carpeta_proyecto"]),
            inicio=e(datos["inicio"]),
            fin=e(datos["fin"]),
            integridad="OK" if datos["integridad_ok"] else "CON DIFERENCIAS",
            clase_integridad="ok" if datos["integridad_ok"] else "error",
            errores=datos["total_errores"],
            avisos=datos["total_avisos"],
            filas_agentes=filas_agentes,
            hallazgos=hallazgos,
            hojas=hojas,
            archivos=archivos,
        )
        ruta = os.path.join(carpeta, "reporte.html")
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
        return [ruta]
