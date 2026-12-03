from __future__ import annotations

import os


class CargadorEnv:
    """Lee el archivo .env local (claves que no se suben a git) y las pone en el entorno
    solo si no estaban ya definidas."""

    def cargar(self, ruta: str) -> list[str]:
        cargadas: list[str] = []
        if not os.path.isfile(ruta):
            return cargadas
        with open(ruta, encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea or linea.startswith("#") or "=" not in linea:
                    continue
                nombre, valor = (x.strip() for x in linea.split("=", 1))
                valor = valor.strip('"').strip("'")
                if valor and nombre and nombre not in os.environ:
                    os.environ[nombre] = valor
                    cargadas.append(nombre)
        return cargadas
