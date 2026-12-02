from __future__ import annotations

import re
from collections import Counter

from planos.core.tipos.tipo_marco import TipoMarco


class ClasificadorMarcos:
    """Deduce qué contiene un marco de CYPE a partir de sus capas y de los nombres de vigas."""

    _VIGA = re.compile(r"\bV-(\d)(\d+)\b")

    _ARCHIVO_CIMENTACION = re.compile(r"VCIM|VIGAS?[ _-]*CIM", re.IGNORECASE)

    def por_nombre_archivo(self, archivo: str, tipo: TipoMarco) -> TipoMarco:
        """Un DWG llamado VCIM / VIGAS CIM es la exportación de vigas de cimentación aunque sus
        vigas no se hayan renombrado V-0xx: no deben confundirse con las vigas de un piso."""
        if not self._ARCHIVO_CIMENTACION.search(archivo):
            return tipo
        return {TipoMarco.PLANTA_PISO: TipoMarco.PLANTA_VCIM, TipoMarco.DESPIECE_VIGAS: TipoMarco.DESPIECE_VCIM}.get(tipo, tipo)

    def clasificar(self, capas: Counter, textos: list[str]) -> tuple[TipoMarco, tuple[str, ...]]:
        nombres = tuple(sorted({m.group(0) for t in textos for m in self._VIGA.finditer(t)}))
        de_cimentacion = any(n.startswith("V-0") for n in nombres)
        de_pisos = any(not n.startswith("V-0") for n in nombres)
        tiene = lambda prefijo: any(c.startswith(prefijo) for c in capas)  # noqa: E731
        if capas.get("CIM_DIB_ARMADOS"):
            return TipoMarco.PLANTA_CIMENTACION, nombres
        if capas.get("CARGCIM"):
            return TipoMarco.CARGAS, nombres
        if capas.get("ZAP_CONTORNO"):
            return TipoMarco.PLANTA_CIMENTACION, nombres
        if tiene("PILCP"):
            return TipoMarco.COLUMNAS, nombres
        if tiene("ALZ_"):
            if de_cimentacion and not de_pisos:
                return TipoMarco.DESPIECE_VCIM, nombres
            return TipoMarco.DESPIECE_VIGAS, nombres
        if capas.get("VIG_CARAS"):
            if de_cimentacion and not de_pisos:
                return TipoMarco.PLANTA_VCIM, nombres
            if de_pisos:
                return TipoMarco.PLANTA_PISO, nombres
        if tiene("ESC_"):
            return TipoMarco.ESCALERA, nombres
        if capas.get("CARGCIM"):
            return TipoMarco.CARGAS, nombres
        return TipoMarco.DESCONOCIDO, nombres
