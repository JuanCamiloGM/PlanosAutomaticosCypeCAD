"""Compara un plano generado contra la entrega hecha a mano por el usuario (solo lectura).

Uso:
    python herramientas/comparar_con_entrega.py <generado.dxf|dwg> <entrega.dwg|dxf> --salida <informe.md>

Mide lo que se puede medir sin interpretar el dibujo:
  - hojas: cuántas y qué hay en cada una (por las capas de CYPE que contiene);
  - contenido de CYPE: entidades por capa de CYPE (si algo de la entrega no está, falta en el plano);
  - aspecto: color, tipo y grosor de línea de las capas comunes;
  - estilos de texto y de cota usados;
  - viguetas: nombres de vigueta por hoja; pórticos de vigas.
Los DWG se convierten en una copia (caché); nunca se tocan los originales.
"""

from __future__ import annotations

import argparse
import collections
import os
import re
import sys

import ezdxf
from ezdxf import bbox

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "backend"))

from planos.composicion.contenedor import Contenedor  # noqa: E402

PREFIJOS_CYPE = ("ALZ", "ARM_", "CIM_", "ZAP_", "VIG_", "COLUMNA", "SEC", "PILCP", "ESC_", "TAB", "CARGCIM", "TEXTO_TABLAS")
GRUPOS = {  # qué hay en una hoja, según las capas de CYPE que contiene
    "planta de cimentación": ("ZAP_CONTORNO", "CIM_GEOMETRIA"),
    "despiece de zapatas/VCIM": ("CIM_DIB_ARMADOS",),
    "planta de piso": ("VIG_CARAS",),
    "despiece de vigas": ("ALZ_CONT_VIG_HORMIGON",),
    "despiece de columnas": ("PILCP_ARM_LONG_REFERENCIA",),
    "escalera": ("ESC_CONTORNO_ESCALERA",),
}
VIGUETA = re.compile(r"\bVT[A-Z0-9]*\s*\(", re.I)


class LectorPlano:
    """Lee un DXF una sola vez y deja lo que la comparación necesita."""

    PROPORCION_A1 = 43.0 / 30.5

    def __init__(self, ruta_dxf: str) -> None:
        self.doc = ezdxf.readfile(ruta_dxf)
        msp = self.doc.modelspace()
        self.entidades = []
        for e in msp:
            try:
                caja = bbox.extents([e], fast=True)
            except Exception:  # noqa: BLE001 - entidades raras sin caja: se cuentan sin hoja
                caja = None
            centro = ((caja.extmin.x + caja.extmax.x) / 2, (caja.extmin.y + caja.extmax.y) / 2) if caja and caja.has_data else None
            self.entidades.append((e, centro))
        self.hojas = self._hojas()

    def _hojas(self) -> list[tuple[float, float, float, float]]:
        rects = []
        for e, _ in self.entidades:
            if e.dxftype() not in ("LWPOLYLINE", "POLYLINE") or not e.is_closed:
                continue
            pts = list(e.get_points("xy")) if e.dxftype() == "LWPOLYLINE" else [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
            if not 4 <= len(pts) <= 5:
                continue
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            w, h = max(xs) - min(xs), max(ys) - min(ys)
            if h > 0 and abs(w / h - self.PROPORCION_A1) < 0.04 * self.PROPORCION_A1:
                rects.append((min(xs), min(ys), max(xs), max(ys)))
        if not rects:
            return []
        mayor = max(r[2] - r[0] for r in rects)
        grandes = sorted((r for r in rects if r[2] - r[0] >= 0.85 * mayor), key=lambda r: -(r[2] - r[0]) * (r[3] - r[1]))
        unicas = []
        for r in grandes:
            if not any(u[0] - 0.1 <= r[0] and r[2] <= u[2] + 0.1 and u[1] - 0.1 <= r[1] and r[3] <= u[3] + 0.1 for u in unicas):
                unicas.append(r)
        alto = min(r[3] - r[1] for r in unicas)
        return sorted(unicas, key=lambda r: (round(-r[3] / (0.5 * alto)), r[0]))

    def hoja_de(self, centro) -> int | None:
        if centro is None:
            return None
        for i, (x0, y0, x1, y1) in enumerate(self.hojas):
            if x0 <= centro[0] <= x1 and y0 <= centro[1] <= y1:
                return i
        return None

    def por_hoja(self) -> list[collections.Counter]:
        conteos = [collections.Counter() for _ in self.hojas]
        for e, c in self.entidades:
            i = self.hoja_de(c)
            if i is not None:
                conteos[i][e.dxf.layer] += 1
        return conteos

    def capas_cype(self) -> collections.Counter:
        return collections.Counter(e.dxf.layer for e, _ in self.entidades if e.dxf.layer.upper().startswith(PREFIJOS_CYPE))

    def textos(self):
        for e, c in self.entidades:
            if e.dxftype() in ("TEXT", "MTEXT"):
                yield (e.plain_text() if e.dxftype() == "MTEXT" else e.dxf.text), e, c


class ComparadorEntrega:
    """Arma el informe de diferencias entre el plano generado y la entrega."""

    def __init__(self, generado: LectorPlano, entrega: LectorPlano) -> None:
        self.g, self.e = generado, entrega

    def informe(self, nombre_g: str, nombre_e: str) -> str:
        lineas = [f"# Comparación: generado vs. entrega", "", f"- Generado: `{nombre_g}`", f"- Entrega: `{nombre_e}`", ""]
        lineas += self._hojas() + self._contenido() + self._viguetas() + self._capas() + self._estilos()
        return "\n".join(lineas) + "\n"

    @staticmethod
    def _contenido_hoja(conteo: collections.Counter) -> str:
        partes = [g for g, capas in GRUPOS.items() if any(conteo.get(c, 0) for c in capas)]
        return ", ".join(partes) or "—"

    def _hojas(self) -> list[str]:
        cg, ce = self.g.por_hoja(), self.e.por_hoja()
        filas = ["## Hojas", "", f"Generado: **{len(cg)}** hojas · Entrega: **{len(ce)}** hojas", "",
                 "| Hoja | Generado | Entrega |", "|---|---|---|"]
        for i in range(max(len(cg), len(ce))):
            a = self._contenido_hoja(cg[i]) if i < len(cg) else "(no existe)"
            b = self._contenido_hoja(ce[i]) if i < len(ce) else "(no existe)"
            filas.append(f"| E{i + 1} | {a} | {b} |")
        return filas + [""]

    def _contenido(self) -> list[str]:
        g, e = self.g.capas_cype(), self.e.capas_cype()
        faltan = sorted((c, e[c], g.get(c, 0)) for c in e if g.get(c, 0) < e[c])
        sobran = sorted((c, e.get(c, 0), g[c]) for c in g if g[c] > e.get(c, 0))
        filas = ["## Contenido de CYPE (entidades por capa)", "",
                 "Si la entrega tiene más entidades de una capa de CYPE que el plano generado, algo de la entrega no "
                 "está en el plano (o la entrega tiene contenido de otra versión del modelo).", ""]
        if faltan:
            filas += ["**Menos en el generado que en la entrega:**", "", "| Capa | Entrega | Generado |", "|---|---|---|"]
            filas += [f"| {c} | {a} | {b} |" for c, a, b in faltan]
            filas.append("")
        if sobran:
            filas += ["**Más en el generado que en la entrega:**", "", "| Capa | Entrega | Generado |", "|---|---|---|"]
            filas += [f"| {c} | {a} | {b} |" for c, a, b in sobran]
            filas.append("")
        if not faltan and not sobran:
            filas += ["Iguales en todas las capas de CYPE.", ""]
        return filas

    def _viguetas(self) -> list[str]:
        def por_hoja(lector):
            c = collections.Counter()
            for t, _, centro in lector.textos():
                if VIGUETA.search(t or ""):
                    c[lector.hoja_de(centro)] += 1
            return c
        g, e = por_hoja(self.g), por_hoja(self.e)
        porticos_g = sum(1 for t, ent, _ in self.g.textos() if ent.dxf.layer == "ALZ_REF_REFERENCIA_PORTICO")
        porticos_e = sum(1 for t, ent, _ in self.e.textos() if ent.dxf.layer == "ALZ_REF_REFERENCIA_PORTICO")
        filas = ["## Placa y vigas", "",
                 f"- Nombres de vigueta: generado **{sum(g.values())}**, entrega **{sum(e.values())}** "
                 "(la entrega puede tener un nombre por tramo y el generado uno por tramo entre riostras)",
                 f"- Nombres de pórtico (despieces de vigas): generado **{porticos_g}**, entrega **{porticos_e}**", ""]
        return filas

    def _capas(self) -> list[str]:
        filas = ["## Aspecto de las capas comunes (color / tipo de línea / grosor)", ""]
        dif = []
        usadas_e = {e.dxf.layer for e, _ in self.e.entidades}
        for capa in self.g.doc.layers:
            n = capa.dxf.name
            if n not in self.e.doc.layers or n not in usadas_e:
                continue
            otra = self.e.doc.layers.get(n)
            a = (capa.dxf.color, capa.dxf.linetype.upper(), capa.dxf.lineweight)
            b = (otra.dxf.color, otra.dxf.linetype.upper(), otra.dxf.lineweight)
            if a != b:
                dif.append(f"| {n} | {a} | {b} |")
        if dif:
            filas += ["| Capa | Generado | Entrega |", "|---|---|---|"] + dif
        else:
            filas.append("Todas las capas comunes tienen el mismo color, tipo y grosor de línea.")
        propias = sorted({e.dxf.layer for e, _ in self.g.entidades} - usadas_e)
        filas += ["", f"Capas del generado que la entrega no usa: {', '.join(propias) or 'ninguna'}", ""]
        return filas

    def _estilos(self) -> list[str]:
        def usados(lector):
            cotas = collections.Counter(e.dxf.get("dimstyle", "") for e, _ in lector.entidades if e.dxftype() == "DIMENSION")
            textos = collections.Counter(e.dxf.get("style", "") for e, _ in lector.entidades if e.dxftype() in ("TEXT", "MTEXT")
                                         and not e.dxf.layer.upper().startswith(PREFIJOS_CYPE))
            return cotas, textos
        cg, tg = usados(self.g)
        ce, te = usados(self.e)
        return ["## Estilos (fuera de CYPE)", "",
                f"- Cotas generado: {dict(cg.most_common(8))}",
                f"- Cotas entrega: {dict(ce.most_common(8))}",
                f"- Textos generado: {dict(tg.most_common(8))}",
                f"- Textos entrega: {dict(te.most_common(8))}", ""]


def _dxf(contenedor: Contenedor, ruta: str) -> str:
    if ruta.lower().endswith(".dxf"):
        return ruta
    destino = os.path.join(contenedor.ajustes.carpeta_cache, "_comparar", os.path.splitext(os.path.basename(ruta))[0] + ".dxf")
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    if not os.path.isfile(destino) or os.path.getmtime(destino) < os.path.getmtime(ruta):
        contenedor.conversor.dwg_a_dxf(ruta, destino)
    return destino


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("generado")
    p.add_argument("entrega")
    p.add_argument("--salida", required=True)
    a = p.parse_args()
    c = Contenedor(RAIZ)
    comparador = ComparadorEntrega(LectorPlano(_dxf(c, a.generado)), LectorPlano(_dxf(c, a.entrega)))
    texto = comparador.informe(os.path.basename(a.generado), os.path.basename(a.entrega))
    with open(a.salida, "w", encoding="utf-8") as f:
        f.write(texto)
    print(f"Informe: {a.salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
