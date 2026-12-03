from __future__ import annotations

import os
import re
from dataclasses import replace

from planos.core.contratos.i_analista_proyecto import IAnalistaProyecto
from planos.core.modelos.dictamen_analista import DictamenAnalista
from planos.core.modelos.expediente_proyecto import ExpedienteProyecto


class AnalistaExpedienteEnDisco(IAnalistaProyecto):
    """Decorador: guarda en disco las imágenes del expediente y delega el dictamen.

    Lo usa la línea de comandos cuando quien analiza es Claude Code (el orquestador): el
    programa deja las recomendaciones por reglas y las imágenes de las plantas en una carpeta,
    y Claude las mira antes de proponer las respuestas al usuario.
    """

    def __init__(self, interno: IAnalistaProyecto, carpeta: str) -> None:
        self._interno = interno
        self._carpeta = carpeta

    @property
    def necesita_imagenes(self) -> bool:
        return True

    def analizar(self, expediente: ExpedienteProyecto) -> DictamenAnalista:
        os.makedirs(self._carpeta, exist_ok=True)
        evidencias = []
        for i, (descripcion, png) in enumerate(expediente.imagenes, start=1):
            nombre = f"{i:02d}_{re.sub(r'[^A-Za-z0-9#+.-]+', '_', descripcion)[:60]}.png"
            ruta = os.path.join(self._carpeta, nombre)
            with open(ruta, "wb") as f:
                f.write(png)
            evidencias.append((descripcion, ruta))
        dictamen = self._interno.analizar(replace(expediente, imagenes=[]))
        return replace(dictamen, evidencias=evidencias)
