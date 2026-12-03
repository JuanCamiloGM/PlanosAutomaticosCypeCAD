from __future__ import annotations

import os
import threading
import uuid

from planos.api.esquemas.solicitud_generacion import SolicitudGeneracion
from planos.api.trabajo import Trabajo
from planos.api.traductor_esquemas import TraductorEsquemas
from planos.composicion.contenedor import Contenedor
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion


class ServicioTrabajos:
    """Analiza proyectos y lanza generaciones en segundo plano (una a la vez)."""

    def __init__(self, contenedor: Contenedor) -> None:
        self._c = contenedor
        self._traductor = TraductorEsquemas()
        self._analisis: dict[str, ContextoEjecucion] = {}
        self._dictamenes: dict = {}
        self._trabajos: dict[str, Trabajo] = {}
        self._candado = threading.Lock()

    def proyectos(self) -> list[str]:
        raiz = self._c.ajustes.raiz_proyectos
        if not raiz or not os.path.isdir(raiz):
            return []
        return sorted(
            (os.path.join(raiz, d) for d in os.listdir(raiz) if d.startswith("EST-") and os.path.isdir(os.path.join(raiz, d))),
            reverse=True,
        )

    def analizar(self, carpeta: str) -> dict:
        analisis, ctx = self._c.analizar().ejecutar(os.path.normpath(carpeta))
        self._analisis[os.path.normpath(carpeta)] = ctx
        self._dictamenes[os.path.normpath(carpeta)] = analisis.dictamen
        return self._traductor.analisis(analisis)

    def generar(self, solicitud: SolicitudGeneracion) -> str:
        carpeta = os.path.normpath(solicitud.carpeta)
        if carpeta not in self._analisis:
            self.analizar(carpeta)
        if not self._candado.acquire(blocking=False):
            raise RuntimeError("Ya hay una generación en curso; espere a que termine")
        trabajo = Trabajo(uuid.uuid4().hex[:12], carpeta)
        self._trabajos[trabajo.id] = trabajo
        dictamen = self._dictamenes.get(carpeta)
        ctx = self._c.contexto(
            self._analisis[carpeta],
            self._traductor.datos(solicitud.rotulo),
            self._traductor.placas(solicitud.placas),
            dictamen.decisiones if dictamen else [],
            solicitud.respuestas,
            (dictamen.resumen + (f" ({dictamen.nota})" if dictamen.nota else "")) if dictamen else "",
        )
        ctx.numeracion_ejes = self._traductor.numeracion(solicitud.numeracion)
        # El inventario del análisis se vuelve a usar: la generación empieza en "memoria".
        hilo = threading.Thread(target=self._correr, args=(trabajo, ctx), daemon=True)
        hilo.start()
        return trabajo.id

    def _correr(self, trabajo: Trabajo, ctx: ContextoEjecucion) -> None:
        try:
            trabajo.reporte = self._c.generar(trabajo.notificador).ejecutar(ctx)
        except Exception as ex:  # noqa: BLE001
            trabajo.error = str(ex)
        finally:
            trabajo.terminado = True
            self._analisis.pop(trabajo.carpeta, None)  # los documentos de salida no se reutilizan
            self._candado.release()

    def trabajo(self, id_trabajo: str) -> Trabajo:
        if id_trabajo not in self._trabajos:
            raise KeyError(id_trabajo)
        return self._trabajos[id_trabajo]
