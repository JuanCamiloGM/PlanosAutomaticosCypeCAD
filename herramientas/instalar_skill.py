"""Instala la skill /planos de Claude Code en este PC (la llama instalar.bat).

Toma orquestador/SKILL.plantilla.md, pone las rutas de esta instalación y la escribe en
%USERPROFILE%\\.claude\\skills\\planos\\SKILL.md. Así, en cualquier carpeta, basta con abrir
Claude Code (con la sesión de la cuenta de este PC) y escribir /planos.
"""

from __future__ import annotations

import os
import sys


def main() -> int:
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    python = os.path.join(raiz, "venv", "Scripts", "python.exe")
    if not os.path.isfile(python):
        python = sys.executable
    cli = os.path.join(raiz, "planos_cli.py")
    trabajo = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PlanosCype", "orquestador")
    with open(os.path.join(raiz, "orquestador", "SKILL.plantilla.md"), encoding="utf-8") as f:
        texto = f.read()
    for clave, valor in {
        "{{PYTHON}}": python,
        "{{CLI}}": cli,
        "{{PYTHON_POSIX}}": python.replace("\\", "/"),
        "{{CLI_POSIX}}": cli.replace("\\", "/"),
        "{{TRABAJO}}": trabajo,
    }.items():
        texto = texto.replace(clave, valor)
    destino = os.path.join(os.path.expanduser("~"), ".claude", "skills", "planos")
    os.makedirs(destino, exist_ok=True)
    os.makedirs(trabajo, exist_ok=True)
    with open(os.path.join(destino, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(texto)
    print(f"Skill /planos instalada en {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
