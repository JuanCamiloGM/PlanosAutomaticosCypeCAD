from __future__ import annotations

import argparse

from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.cli.i_comando import IComando


class ComandoEstado(IComando):
    """Muestra el estado de la instalación."""

    nombre = "estado"
    ayuda = "Revisa la instalación: AutoCAD, carpeta de proyectos, datos fijos del rótulo"

    def __init__(self, servicio: ServicioPlanos) -> None:
        self._servicio = servicio

    def configurar(self, parser: argparse.ArgumentParser) -> None:
        pass

    def ejecutar(self, args: argparse.Namespace) -> dict:
        return self._servicio.estado()
