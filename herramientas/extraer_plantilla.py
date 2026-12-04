"""Lee la plantilla de dibujo del usuario (EST-0000-PLANTILLA.dwg) y guarda lo que el programa
necesita en config/catalogos/plantilla.yaml: capas (color, tipo y grosor de línea, impresión),
estilos de texto y estilos de cota. Se vuelve a correr solo cuando cambia la plantilla.

Uso:
    python herramientas/extraer_plantilla.py [ruta de la plantilla .dwg o .dxf]

El DWG nunca se modifica: se convierte una copia con AutoCAD (accoreconsole) en la caché.
"""

from __future__ import annotations

import collections
import os
import sys

import ezdxf
import yaml

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "backend"))

from planos.composicion.contenedor import Contenedor  # noqa: E402

VARIABLES_COTA = (
    "dimtxt", "dimasz", "dimexe", "dimexo", "dimgap", "dimdec", "dimtad", "dimjust", "dimtih", "dimtoh",
    "dimclrd", "dimclre", "dimclrt", "dimlwd", "dimlwe", "dimscale", "dimlfac", "dimdsep", "dimtofl",
    "dimtix", "dimsah", "dimzin", "dimatfit", "dimtmove", "dimcen", "dimdle", "dimtsz", "dimfxl", "dimfxlon",
)


class ExtractorPlantilla:
    """Saca de la plantilla las propiedades de dibujo que el programa debe copiar."""

    def __init__(self, contenedor: Contenedor) -> None:
        self._c = contenedor

    def dxf(self, ruta: str) -> str:
        if ruta.lower().endswith(".dxf"):
            return ruta
        destino = os.path.join(self._c.ajustes.carpeta_cache, "_plantilla", os.path.splitext(os.path.basename(ruta))[0] + ".dxf")
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        if not os.path.isfile(destino) or os.path.getmtime(destino) < os.path.getmtime(ruta):
            if self._c.conversor is None:
                raise RuntimeError("Se necesita AutoCAD para leer la plantilla DWG")
            self._c.conversor.dwg_a_dxf(ruta, destino)
        return destino

    def extraer(self, ruta_dxf: str, origen: str) -> dict:
        doc = ezdxf.readfile(ruta_dxf)
        usos = collections.Counter(e.dxf.layer for e in doc.modelspace())
        capas = {}
        for capa in doc.layers:
            nombre = capa.dxf.name
            if not usos.get(nombre) and nombre not in ("0", "Defpoints"):
                continue  # capas sin uso en la plantilla: basura heredada, no se copian
            datos = {
                "color": int(capa.dxf.color),
                "tipo_linea": capa.dxf.linetype,
                "grosor": None if capa.dxf.lineweight < 0 else round(capa.dxf.lineweight / 100, 2),
                "imprimir": bool(capa.dxf.get("plot", 1)),
                "entidades": int(usos.get(nombre, 0)),
            }
            if capa.dxf.hasattr("true_color"):
                datos["color_rgb"] = int(capa.dxf.true_color)
            capas[nombre] = datos
        estilos = {
            s.dxf.name: {"fuente": s.dxf.font, "factor_ancho": round(float(s.dxf.width), 4), "altura": round(float(s.dxf.height), 4)}
            for s in doc.styles
            if s.dxf.name
        }
        cotas = {}
        for d in doc.dimstyles:
            variables = {v: d.dxf.get(v) for v in VARIABLES_COTA if d.dxf.hasattr(v)}
            variables = {k: (round(v, 6) if isinstance(v, float) else v) for k, v in variables.items()}
            cotas[d.dxf.name] = {"estilo_texto": d.dxf.get("dimtxsty", "Standard"), "flecha": d.dxf.get("dimblk", ""), "variables": variables}
        return {
            "origen": origen,
            "nota": "Generado por herramientas/extraer_plantilla.py. No editar a mano: volver a extraer.",
            "capas": dict(sorted(capas.items())),
            "estilos_texto": dict(sorted(estilos.items())),
            "estilos_cota": dict(sorted(cotas.items())),
        }


def main() -> int:
    ruta = sys.argv[1] if len(sys.argv) > 1 else os.path.join(RAIZ, "EST-0000-PLANTILLA.dwg")
    if not os.path.isfile(ruta):
        print(f"No existe la plantilla: {ruta}")
        return 1
    extractor = ExtractorPlantilla(Contenedor(RAIZ))
    datos = extractor.extraer(extractor.dxf(ruta), os.path.basename(ruta))
    destino = os.path.join(RAIZ, "config", "catalogos", "plantilla.yaml")
    with open(destino, "w", encoding="utf-8") as f:
        yaml.safe_dump(datos, f, allow_unicode=True, sort_keys=False, width=120)
    print(f"{len(datos['capas'])} capas, {len(datos['estilos_texto'])} estilos de texto, "
          f"{len(datos['estilos_cota'])} estilos de cota -> {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
