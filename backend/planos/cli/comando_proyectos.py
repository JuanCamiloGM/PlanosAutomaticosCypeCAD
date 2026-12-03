from __future__ import annotations

import argparse
import os

from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.cli.i_comando import IComando


class ComandoProyectos(IComando):
    """Lista las carpetas de proyecto."""

    nombre = "proyectos"
    ayuda = "Lista las carpetas EST-XXXX (opcionalmente filtradas por texto)"

    def __init__(self, servicio: ServicioPlanos) -> None:
        self._servicio = servicio

    def configurar(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("filtro", nargs="?", default="", help="Texto a buscar, p. ej. 0386")

    def ejecutar(self, args: argparse.Namespace) -> dict:
        filtro = args.filtro.lower()
        lista = [p for p in self._servicio.proyectos() if filtro in os.path.basename(p).lower()]
        return {"proyectos": lista}
