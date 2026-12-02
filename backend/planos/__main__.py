"""Punto de entrada: `python -m planos` abre el servidor local y la interfaz en el navegador."""

from __future__ import annotations

import argparse
import os
import threading
import webbrowser


def main() -> None:
    raiz = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    parser = argparse.ArgumentParser(prog="planos")
    parser.add_argument("--sin-navegador", action="store_true", help="No abrir el navegador")
    args = parser.parse_args()

    import uvicorn

    from planos.api.aplicacion_web import crear_aplicacion
    from planos.composicion.contenedor import Contenedor

    contenedor = Contenedor(raiz)
    puerto = contenedor.ajustes.puerto
    app = crear_aplicacion(contenedor)
    if not args.sin_navegador:
        threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{puerto}/")).start()
    uvicorn.run(app, host="127.0.0.1", port=puerto, log_level="warning")


if __name__ == "__main__":
    main()
