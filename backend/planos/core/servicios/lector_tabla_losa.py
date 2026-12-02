from __future__ import annotations

import re

from planos.core.modelos.losa_cype import LosaCype


class LectorTablaLosa:
    """Interpreta los textos de la tabla de losa de CYPE (en cm) y los pasa a metros."""

    def leer(self, nivel: str, textos: list[str]) -> LosaCype | None:
        unido = " | ".join(textos)
        if "losa" not in unido.lower():
            return None
        intereje = self._cm(r"Intereje:\s*([\d.,]+)\s*cm", unido)
        nervio = self._cm(r"Ancho del nervio:\s*([\d.,]+)\s*cm", unido)
        bovedilla = self._cm(r"Altura de bovedilla:\s*([\d.,]+)\s*cm", unido)
        capa = self._cm(r"Espesor capa compresi.n:\s*([\d.,]+)\s*cm", unido)
        altura = bovedilla + capa if bovedilla is not None and capa is not None else None
        return LosaCype(nivel, intereje, nervio, round(altura, 3) if altura is not None else None)

    @staticmethod
    def _cm(patron: str, texto: str) -> float | None:
        m = re.search(patron, texto)
        return round(float(m.group(1).replace(",", ".")) / 100.0, 4) if m else None
