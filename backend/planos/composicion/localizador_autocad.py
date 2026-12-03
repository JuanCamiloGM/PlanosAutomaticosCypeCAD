from __future__ import annotations

import glob
import os
import re


class LocalizadorAutocad:
    """Encuentra accoreconsole.exe. Respeta la ruta configurada si existe; si no (otro PC con
    otra versión de AutoCAD), toma la versión más reciente instalada en Program Files."""

    PATRON = os.path.join("Autodesk", "AutoCAD *", "accoreconsole.exe")

    def localizar(self, configurada: str) -> str:
        if configurada and os.path.isfile(configurada):
            return configurada
        bases = {os.environ.get("ProgramW6432", ""), os.environ.get("ProgramFiles", ""), r"C:\Program Files"}
        encontradas = [r for b in bases if b for r in glob.glob(os.path.join(b, self.PATRON))]
        if not encontradas:  # algo legible para el mensaje "no se encontró AutoCAD en ..."
            return configurada or os.path.join(r"C:\Program Files", self.PATRON)
        return max(encontradas, key=self._version)

    @staticmethod
    def _version(ruta: str) -> int:
        m = re.search(r"AutoCAD (\d{4})", ruta)
        return int(m.group(1)) if m else 0
