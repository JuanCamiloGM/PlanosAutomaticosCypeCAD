from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace

from planos.aplicacion.lector_solicitud import LectorSolicitud
from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.cli.i_comando import IComando


class ComandoGenerar(IComando):
    """Genera los planos con una solicitud confirmada."""

    nombre = "generar"
    ayuda = "Genera los planos con una solicitud confirmada por el usuario (JSON); el avance sale por stderr"

    def __init__(self, servicio: ServicioPlanos) -> None:
        self._servicio = servicio

    def configurar(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--solicitud", required=True, help="Archivo JSON con la solicitud (ver 'analizar')")
        parser.add_argument("--salida", help="Carpeta de salida (por defecto <proyecto>/PLANOS-IA/<fecha>)")

    def ejecutar(self, args: argparse.Namespace) -> dict:
        with open(args.solicitud, encoding="utf-8") as f:
            solicitud = LectorSolicitud().leer(json.load(f))
        if args.salida:
            solicitud = replace(solicitud, carpeta_salida=args.salida)
        sesion = self._servicio.analizar(solicitud.carpeta)
        reporte = self._servicio.generar(sesion, solicitud, self._servicio.notificador_consola(sys.stderr))
        return self._servicio.resumen(reporte)
