from __future__ import annotations

import os


class GuardiaRutas:
    """La regla "nada fuera de lo pactado" hecha código: el programa nunca escribe dentro de la
    carpeta de proyectos (MODELO de CYPE, ENTREGA, memoria...), salvo en <proyecto>/PLANOS-IA."""

    def __init__(self, raiz_proyectos: str, subcarpeta_salida: str) -> None:
        self._raiz = raiz_proyectos
        self._salida = subcarpeta_salida.lower()

    def exigir_escribible(self, ruta: str, carpeta_proyecto: str = "") -> None:
        destino = os.path.normcase(os.path.abspath(ruta))
        for protegida in (self._raiz, carpeta_proyecto):
            if not protegida:
                continue
            base = os.path.normcase(os.path.abspath(protegida))
            if destino != base and not destino.startswith(base + os.sep):
                continue
            partes = os.path.relpath(destino, base).lower().split(os.sep)
            if self._salida not in partes:
                raise PermissionError(
                    f"No se escribe dentro de las carpetas de proyecto (solo en {self._salida.upper()}): {ruta}"
                )
