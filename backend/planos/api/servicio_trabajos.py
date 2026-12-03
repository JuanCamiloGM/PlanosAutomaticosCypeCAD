from __future__ import annotations

import os
import threading
import uuid

from planos.api.esquemas.solicitud_generacion import SolicitudGeneracion
from planos.api.trabajo import Trabajo
from planos.aplicacion.lector_solicitud import LectorSolicitud
from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.aplicacion.sesion_analisis import SesionAnalisis


class ServicioTrabajos:
    """Lado web: guarda el análisis entre pantallas y corre la generación en segundo plano
    (una a la vez). La lógica es la de ServicioPlanos, la misma de la línea de comandos."""

    def __init__(self, planos: ServicioPlanos) -> None:
        self._planos = planos
        self._lector = LectorSolicitud()
        self._sesiones: dict[str, SesionAnalisis] = {}
        self._trabajos: dict[str, Trabajo] = {}
        self._candado = threading.Lock()

    def estado(self) -> dict:
        return self._planos.estado()

    def proyectos(self) -> list[str]:
        return self._planos.proyectos()

    def analizar(self, carpeta: str) -> dict:
        sesion = self._planos.analizar(carpeta)
        self._sesiones[os.path.normpath(carpeta)] = sesion
        return self._planos.describir(sesion)

    def generar(self, esquema: SolicitudGeneracion) -> str:
        solicitud = self._lector.leer(esquema.model_dump())
        carpeta = os.path.normpath(solicitud.carpeta)
        if carpeta not in self._sesiones:
            self.analizar(carpeta)
        if not self._candado.acquire(blocking=False):
            raise RuntimeError("Ya hay una generación en curso; espere a que termine")
        trabajo = Trabajo(uuid.uuid4().hex[:12], carpeta, self._planos.registro_progreso())
        self._trabajos[trabajo.id] = trabajo
        sesion = self._sesiones.pop(carpeta)  # los documentos de salida no se reutilizan
        hilo = threading.Thread(target=self._correr, args=(trabajo, sesion, solicitud), daemon=True)
        hilo.start()
        return trabajo.id

    def _correr(self, trabajo: Trabajo, sesion: SesionAnalisis, solicitud) -> None:
        try:
            trabajo.reporte = self._planos.generar(sesion, solicitud, trabajo.notificador)
        except Exception as ex:  # noqa: BLE001
            trabajo.error = str(ex)
        finally:
            trabajo.terminado = True
            self._candado.release()

    def trabajo(self, id_trabajo: str) -> Trabajo:
        if id_trabajo not in self._trabajos:
            raise KeyError(id_trabajo)
        return self._trabajos[id_trabajo]

    def reporte(self, trabajo: Trabajo) -> dict | None:
        return self._planos.reporte(trabajo.reporte) if trabajo.reporte else None
