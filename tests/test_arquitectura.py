"""Reglas de arquitectura (del usuario): una clase por archivo y capas desacopladas."""

import ast
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parents[1] / "backend" / "planos"
EXTERNAS = {"ezdxf", "shapely", "pymupdf", "fitz", "yaml", "fastapi", "pydantic", "uvicorn"}


def _modulos():
    return [p for p in RAIZ.rglob("*.py") if "__pycache__" not in p.parts]


def _importa(ruta: pathlib.Path) -> set[str]:
    arbol = ast.parse(ruta.read_text(encoding="utf-8"))
    nombres = set()
    for nodo in ast.walk(arbol):
        if isinstance(nodo, ast.Import):
            nombres |= {a.name for a in nodo.names}
        elif isinstance(nodo, ast.ImportFrom) and nodo.module:
            nombres.add(nodo.module)
    return nombres


def test_una_clase_por_archivo():
    malos = []
    for p in _modulos():
        clases = [n for n in ast.parse(p.read_text(encoding="utf-8")).body if isinstance(n, ast.ClassDef)]
        if len(clases) > 1:
            malos.append(f"{p.relative_to(RAIZ)}: {[c.name for c in clases]}")
    assert not malos, malos


def test_nucleo_no_depende_de_nadie():
    for p in (RAIZ / "core").rglob("*.py"):
        for m in _importa(p):
            assert not m.startswith(("planos.agentes", "planos.infraestructura", "planos.api", "planos.casos_uso", "planos.composicion")), (p, m)
            assert m.split(".")[0] not in EXTERNAS, (p, m)


def test_agentes_y_casos_de_uso_solo_usan_contratos():
    for carpeta in ("agentes", "casos_uso"):
        for p in (RAIZ / carpeta).rglob("*.py"):
            for m in _importa(p):
                assert not m.startswith(("planos.infraestructura", "planos.api", "planos.composicion")), (p, m)
                assert m.split(".")[0] not in EXTERNAS, (p, m)


def test_infraestructura_no_conoce_agentes_ni_api():
    for p in (RAIZ / "infraestructura").rglob("*.py"):
        for m in _importa(p):
            assert not m.startswith(("planos.agentes", "planos.api", "planos.casos_uso", "planos.composicion")), (p, m)
