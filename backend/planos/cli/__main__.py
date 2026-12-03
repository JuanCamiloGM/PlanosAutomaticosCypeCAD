"""`python -m planos.cli <comando>`: raíz de composición de la línea de comandos."""

from __future__ import annotations

import os
import sys

from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.cli.aplicacion_cli import AplicacionCli
from planos.cli.comando_analizar import ComandoAnalizar
from planos.cli.comando_estado import ComandoEstado
from planos.cli.comando_generar import ComandoGenerar
from planos.cli.comando_proyectos import ComandoProyectos
from planos.cli.comando_renderizar import ComandoRenderizar
from planos.composicion.contenedor import Contenedor


def main(argv: list[str] | None = None) -> int:
    raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    servicio = ServicioPlanos(Contenedor(raiz))
    comandos = [
        ComandoEstado(servicio),
        ComandoProyectos(servicio),
        ComandoAnalizar(servicio),
        ComandoGenerar(servicio),
        ComandoRenderizar(servicio),
    ]
    return AplicacionCli(comandos).ejecutar(sys.argv[1:] if argv is None else argv)


if __name__ == "__main__":
    sys.exit(main())
