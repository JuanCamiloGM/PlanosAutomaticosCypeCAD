from __future__ import annotations

import argparse

from planos.aplicacion.servicio_planos import ServicioPlanos
from planos.cli.i_comando import IComando
from planos.core.modelos.caja import Caja


class ComandoRenderizar(IComando):
    """Convierte hojas de un plano en imágenes (solo lectura)."""

    nombre = "renderizar"
    ayuda = "Convierte las hojas de un DWG/DXF (generado o de una entrega) en imágenes PNG, solo lectura"

    def __init__(self, servicio: ServicioPlanos) -> None:
        self._servicio = servicio

    def configurar(self, parser: argparse.ArgumentParser) -> None:
        parser.add_argument("archivo", help="DWG o DXF")
        parser.add_argument("--salida", required=True, help="Carpeta donde dejar las imágenes")
        parser.add_argument("--hojas", help="Números de hoja separados por coma, p. ej. 1,3 (por defecto todas)")
        parser.add_argument("--zona", help="Recorte en coordenadas del dibujo: xmin,ymin,xmax,ymax")
        parser.add_argument("--ancho", type=int, default=1800, help="Ancho de cada imagen en píxeles")

    def ejecutar(self, args: argparse.Namespace) -> dict:
        hojas = [int(x) for x in args.hojas.split(",")] if args.hojas else None
        zona = None
        if args.zona:
            x0, y0, x1, y1 = (float(v) for v in args.zona.split(","))
            zona = Caja(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1))
        if not 400 <= args.ancho <= 4000:
            raise ValueError("--ancho debe estar entre 400 y 4000 píxeles")
        return {"imagenes": self._servicio.renderizar(args.archivo, args.salida, args.ancho, hojas, zona)}
