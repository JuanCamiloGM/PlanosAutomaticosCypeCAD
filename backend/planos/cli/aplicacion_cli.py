from __future__ import annotations

import argparse
import json
import sys

from planos.aplicacion.solicitud_invalida import SolicitudInvalida
from planos.cli.i_comando import IComando


class AplicacionCli:
    """Despacha los comandos. Salida normal: un solo JSON con "ok". Avance: stderr.
    Código de salida 0 = bien, 1 = error (el JSON dice cuál)."""

    def __init__(self, comandos: list[IComando]) -> None:
        self._comandos = {c.nombre: c for c in comandos}

    def ejecutar(self, argv: list[str]) -> int:
        for flujo in (sys.stdout, sys.stderr):
            if hasattr(flujo, "reconfigure"):
                flujo.reconfigure(encoding="utf-8")
        parser = argparse.ArgumentParser(prog="planos", description="Planos automáticos CYPE (línea de comandos)")
        sub = parser.add_subparsers(dest="comando", required=True)
        for c in self._comandos.values():
            c.configurar(sub.add_parser(c.nombre, help=c.ayuda, description=c.ayuda))
        args = parser.parse_args(argv)
        try:
            resultado = {"ok": True, **self._comandos[args.comando].ejecutar(args)}
            codigo = 0
        except SolicitudInvalida as ex:
            resultado, codigo = {"ok": False, "error": "Solicitud incompleta o inválida", "errores": ex.errores}, 1
        except (FileNotFoundError, PermissionError, ValueError, RuntimeError, KeyError, json.JSONDecodeError) as ex:
            resultado, codigo = {"ok": False, "error": f"{type(ex).__name__}: {ex}"}, 1
        print(json.dumps(resultado, ensure_ascii=False, indent=2, default=str))
        return codigo
