import os

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from planos.api.esquemas.solicitud_generacion import SolicitudGeneracion
from planos.api.servicio_trabajos import ServicioTrabajos
from planos.aplicacion.solicitud_invalida import SolicitudInvalida


def crear_rutas_trabajos(servicio: ServicioTrabajos) -> APIRouter:
    rutas = APIRouter(prefix="/api", tags=["trabajos"])

    @rutas.post("/generar")
    def generar(solicitud: SolicitudGeneracion) -> dict:
        try:
            return {"id": servicio.generar(solicitud)}
        except SolicitudInvalida as ex:
            raise HTTPException(422, ex.errores) from ex
        except RuntimeError as ex:
            raise HTTPException(409, str(ex)) from ex

    @rutas.get("/trabajos/{id_trabajo}")
    def estado(id_trabajo: str, desde: int = 0) -> dict:
        try:
            t = servicio.trabajo(id_trabajo)
        except KeyError as ex:
            raise HTTPException(404, "Trabajo inexistente") from ex
        eventos = [
            {"agente": e.agente, "estado": e.estado.value, "mensaje": e.mensaje, "paso": e.paso, "total": e.total}
            for e in t.notificador.eventos(desde)
        ]
        return {
            "terminado": t.terminado,
            "error": t.error,
            "eventos": eventos,
            "reporte": servicio.reporte(t),
        }

    @rutas.get("/trabajos/{id_trabajo}/reporte")
    def reporte_html(id_trabajo: str) -> FileResponse:
        t = servicio.trabajo(id_trabajo)
        ruta = next((a for a in (t.reporte.archivos if t.reporte else []) if a.endswith(".html")), None)
        if not ruta or not os.path.isfile(ruta):
            raise HTTPException(404, "El reporte aún no existe")
        return FileResponse(ruta, media_type="text/html")

    return rutas
