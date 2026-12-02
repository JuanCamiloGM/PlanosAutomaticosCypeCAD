from __future__ import annotations

import re


class OrdenadorNombres:
    """Orden natural de nombres de CYPE: C2 < C10, V-101 < V-102, piso de una viga."""

    _NUM = re.compile(r"(\d+)")
    _VIGA = re.compile(r"V-(\d)(\d+)")

    def clave(self, nombre: str) -> tuple:
        partes = self._NUM.split(nombre)
        return tuple(int(p) if p.isdigit() else p for p in partes)

    def piso_de_viga(self, nombre: str) -> int | None:
        m = self._VIGA.search(nombre)
        return int(m.group(1)) if m else None

    def numero_de_viga(self, nombre: str) -> int | None:
        m = self._VIGA.search(nombre)
        return int(m.group(1) + m.group(2)) if m else None
