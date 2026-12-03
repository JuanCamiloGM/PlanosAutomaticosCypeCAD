from __future__ import annotations

import os

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from planos import __version__
from planos.api.rutas.rutas_proyectos import crear_rutas_proyectos
from planos.api.rutas.rutas_trabajos import crear_rutas_trabajos
from planos.api.servicio_trabajos import ServicioTrabajos
from planos.composicion.contenedor import Contenedor


def crear_aplicacion(contenedor: Contenedor) -> FastAPI:
    """Crea la app web: API en /api y la interfaz (carpeta frontend) en /."""
    app = FastAPI(title="Planos automáticos CYPE", version=__version__)
    servicio = ServicioTrabajos(contenedor)
    app.include_router(crear_rutas_proyectos(servicio))
    app.include_router(crear_rutas_trabajos(servicio))

    @app.get("/api/estado")
    def estado() -> dict:
        return {
            "version": __version__,
            "autocad": contenedor.conversor is not None,
            "ia": contenedor.ia_disponible,
            "accoreconsole": contenedor.ajustes.accoreconsole,
        }

    frontend = os.path.join(contenedor.raiz, "frontend")
    app.mount("/", StaticFiles(directory=frontend, html=True), name="frontend")
    return app
