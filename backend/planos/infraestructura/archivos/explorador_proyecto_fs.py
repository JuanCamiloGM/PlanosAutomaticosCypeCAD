from __future__ import annotations

import os
import re

from planos.core.contratos.i_explorador_proyecto import IExploradorProyecto
from planos.core.modelos.proyecto_localizado import ProyectoLocalizado


class ExploradorProyectoFs(IExploradorProyecto):
    """Busca en la carpeta EST-XXXX: la carpeta de modelo de CYPE, sus DWG y la memoria.

    No abre ni modifica ningún archivo; solo lista.
    """

    _CODIGO = re.compile(r"(EST-\d{3,5})")

    def explorar(self, carpeta: str) -> ProyectoLocalizado:
        if not os.path.isdir(carpeta):
            raise FileNotFoundError(f"La carpeta no existe: {carpeta}")
        nombre = os.path.basename(os.path.normpath(carpeta))
        m = self._CODIGO.search(nombre)
        avisos: list[str] = []
        codigo = m.group(1) if m else ""
        if not codigo:
            avisos.append("El nombre de la carpeta no tiene el código EST-XXXX")
        modelo = self._carpeta_modelo(carpeta)
        dwgs: list[str] = []
        if modelo is None:
            avisos.append("No se encontró una carpeta de modelo de CYPE (MODELO...)")
        else:
            dwgs = sorted(
                os.path.join(modelo, f) for f in os.listdir(modelo) if f.lower().endswith(".dwg")
            )
            if not dwgs:
                avisos.append(f"La carpeta {os.path.basename(modelo)} no tiene archivos DWG")
        memoria = self._memoria(carpeta)
        if memoria is None:
            avisos.append("No se encontró la memoria de cálculo en PDF")
        return ProyectoLocalizado(carpeta, codigo, nombre, modelo, tuple(dwgs), memoria, tuple(avisos))

    @staticmethod
    def _carpeta_modelo(carpeta: str) -> str | None:
        candidatas = []
        for raiz, dirs, _ in os.walk(carpeta):
            profundidad = raiz[len(carpeta):].count(os.sep)
            if profundidad > 2:
                dirs[:] = []
                continue
            for d in dirs:
                if d.upper().startswith("MODELO"):
                    ruta = os.path.join(raiz, d)
                    if any(f.lower().endswith(".dwg") for f in os.listdir(ruta)):
                        candidatas.append(ruta)
        if not candidatas:
            return None
        return max(candidatas, key=os.path.getmtime)

    @staticmethod
    def _memoria(carpeta: str) -> str | None:
        encontradas = []
        for raiz, _, archivos in os.walk(carpeta):
            for f in archivos:
                nombre = f.upper()
                if nombre.endswith(".PDF") and "MEMORIA DE CALCULO" in nombre and " ENE" not in nombre:
                    encontradas.append(os.path.join(raiz, f))
        if not encontradas:
            return None
        return max(encontradas, key=os.path.getmtime)
