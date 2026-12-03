from __future__ import annotations

import os
from typing import TextIO

from planos import __version__
from planos.aplicacion.guardia_rutas import GuardiaRutas
from planos.aplicacion.plantilla_solicitud import PlantillaSolicitud
from planos.aplicacion.resumen_reporte import ResumenReporte
from planos.aplicacion.serializador_analisis import SerializadorAnalisis
from planos.aplicacion.sesion_analisis import SesionAnalisis
from planos.aplicacion.solicitud_planos import SolicitudPlanos
from planos.composicion.contenedor import Contenedor
from planos.core.contratos.i_notificador import INotificador
from planos.core.contratos.i_registro_progreso import IRegistroProgreso
from planos.core.modelos.caja import Caja
from planos.core.modelos.reporte_final import ReporteFinal
from planos.core.servicios.serializador_reporte import SerializadorReporte


class ServicioPlanos:
    """Fachada de la aplicación: estado, proyectos, analizar, generar y ver hojas.

    La interfaz web y la línea de comandos (que usa Claude Code como orquestador) llaman a
    esto mismo; ninguna de las dos conoce la infraestructura.
    """

    def __init__(self, contenedor: Contenedor) -> None:
        self._c = contenedor
        self._serializador = SerializadorAnalisis()
        self._plantilla = PlantillaSolicitud(contenedor.ajustes.rotulo)
        self._guardia = GuardiaRutas(contenedor.ajustes.raiz_proyectos, contenedor.ajustes.subcarpeta_salida)

    def estado(self) -> dict:
        return {
            "version": __version__,
            "autocad": self._c.conversor is not None,
            "accoreconsole": self._c.ajustes.accoreconsole,
            "ia": self._c.ia_disponible,
            "raiz_proyectos": self._c.ajustes.raiz_proyectos,
            "raiz_proyectos_existe": os.path.isdir(self._c.ajustes.raiz_proyectos or ""),
            "subcarpeta_salida": self._c.ajustes.subcarpeta_salida,
            "rotulo_fijo": self._c.ajustes.rotulo,
        }

    def proyectos(self) -> list[str]:
        raiz = self._c.ajustes.raiz_proyectos
        if not raiz or not os.path.isdir(raiz):
            return []
        return sorted(
            (os.path.join(raiz, d) for d in os.listdir(raiz) if d.startswith("EST-") and os.path.isdir(os.path.join(raiz, d))),
            reverse=True,
        )

    def analizar(self, carpeta: str, carpeta_imagenes: str | None = None) -> SesionAnalisis:
        """Con `carpeta_imagenes`, el análisis lo revisa el orquestador: reglas + imágenes en disco."""
        if carpeta_imagenes:
            self._guardia.exigir_escribible(carpeta_imagenes, carpeta)
        analista = self._c.analista_orquestado(carpeta_imagenes) if carpeta_imagenes else None
        analisis, ctx = self._c.analizar(analista).ejecutar(os.path.normpath(carpeta))
        return SesionAnalisis(analisis, ctx)

    def describir(self, sesion: SesionAnalisis, con_borrador: bool = False) -> dict:
        datos = self._serializador.a_dict(sesion.analisis)
        if con_borrador:
            borrador = self._plantilla.construir(sesion.analisis)
            datos["solicitud_borrador"] = borrador
            datos["pendientes_usuario"] = self._plantilla.pendientes(sesion.analisis, borrador)
        return datos

    def generar(self, sesion: SesionAnalisis, solicitud: SolicitudPlanos, notificador: INotificador) -> ReporteFinal:
        """Reutiliza el inventario del análisis (la sesión no sirve para una segunda generación)."""
        if solicitud.carpeta_salida:
            self._guardia.exigir_escribible(solicitud.carpeta_salida, solicitud.carpeta)
        dictamen = sesion.analisis.dictamen
        resumen = (dictamen.resumen + (f" ({dictamen.nota})" if dictamen.nota else "")) if dictamen else ""
        ctx = self._c.contexto(
            sesion.ctx,
            solicitud.datos,
            solicitud.placas,
            dictamen.decisiones if dictamen else [],
            solicitud.respuestas,
            resumen,
            solicitud.carpeta_salida,
        )
        ctx.numeracion_ejes = solicitud.numeracion
        return self._c.generar(notificador).ejecutar(ctx)

    def reporte(self, r: ReporteFinal) -> dict:
        return SerializadorReporte().a_dict(r)

    def resumen(self, r: ReporteFinal) -> dict:
        return ResumenReporte().a_dict(r)

    def renderizar(
        self, ruta: str, carpeta_salida: str, ancho_px: int, hojas: list[int] | None = None, zona: Caja | None = None
    ) -> list[dict]:
        self._guardia.exigir_escribible(carpeta_salida)
        imagenes = self._c.renderizar().ejecutar(ruta, ancho_px, hojas, zona)
        os.makedirs(carpeta_salida, exist_ok=True)
        base = os.path.splitext(os.path.basename(ruta))[0]
        salida = []
        for img in imagenes:
            sufijo = f"hoja{img.numero:02d}" if img.numero else "zona"
            destino = os.path.join(carpeta_salida, f"{base}_{sufijo}.png")
            with open(destino, "wb") as f:
                f.write(img.png)
            z = img.zona
            salida.append({"hoja": img.numero or None, "descripcion": img.descripcion, "ruta": destino, "zona": [z.xmin, z.ymin, z.xmax, z.ymax]})
        return salida

    def exigir_escribible(self, ruta: str, carpeta_proyecto: str = "") -> None:
        self._guardia.exigir_escribible(ruta, carpeta_proyecto)

    def registro_progreso(self) -> IRegistroProgreso:
        return self._c.registro_progreso()

    def notificador_consola(self, destino: TextIO | None = None) -> INotificador:
        return self._c.notificador_consola(destino)
