from __future__ import annotations

import argparse
import json
import os

from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.cli.i_comando import IComando


class ComandoAnalizar(IComando):
    """Analiza sin generar y deja el borrador de solicitud con lo que falta preguntar."""

    nombre = "analizar"
    ayuda = "Analiza un proyecto (sin generar): niveles, losas, decisiones, borrador de solicitud y pendientes"

    def __init__(self, servicio: ServicioPlanos) -> None:
        self._servicio = servicio

    def configurar(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("carpeta", help="Carpeta del proyecto EST-XXXX")
        parser.add_argument("--imagenes", help="Carpeta donde dejar las imágenes de las plantas en duda")
        parser.add_argument("--borrador", help="Archivo JSON donde escribir el borrador de solicitud")

    def ejecutar(self, args: argparse.Namespace) -> dict:
        if not os.path.isdir(args.carpeta):
            raise FileNotFoundError(f"No existe la carpeta: {args.carpeta}")
        if args.borrador:
            self._servicio.exigir_escribible(args.borrador, args.carpeta)
        sesion = self._servicio.analizar(args.carpeta, args.imagenes)
        datos = self._servicio.describir(sesion, con_borrador=True)
        if args.borrador:
            os.makedirs(os.path.dirname(os.path.abspath(args.borrador)), exist_ok=True)
            with open(args.borrador, "w", encoding="utf-8") as f:
                json.dump(datos["solicitud_borrador"], f, ensure_ascii=False, indent=2)
            datos["archivo_borrador"] = os.path.abspath(args.borrador)
        return datos
