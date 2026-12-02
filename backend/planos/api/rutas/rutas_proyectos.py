from fastapi import APIRouter, HTTPException

from planos.api.esquemas.solicitud_analisis import SolicitudAnalisis
from planos.api.servicio_trabajos import ServicioTrabajos


def crear_rutas_proyectos(servicio: ServicioTrabajos) -> APIRouter:
    rutas = APIRouter(prefix="/api", tags=["proyectos"])

    @rutas.get("/proyectos")
    def listar() -> list[str]:
        return servicio.proyectos()

    @rutas.post("/analizar")
    def analizar(solicitud: SolicitudAnalisis) -> dict:
        try:
            return servicio.analizar(solicitud.carpeta)
        except FileNotFoundError as ex:
            raise HTTPException(404, str(ex)) from ex
        except RuntimeError as ex:
            raise HTTPException(500, str(ex)) from ex

    return rutas
