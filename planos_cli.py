"""Lanzador de la línea de comandos (lo usa la skill /planos de Claude Code).

Uso: venv\\Scripts\\python.exe planos_cli.py <comando> ...   (ver `planos_cli.py --help`)
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "backend"))

from planos.cli.__main__ import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
