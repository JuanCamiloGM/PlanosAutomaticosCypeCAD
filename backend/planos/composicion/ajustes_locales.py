from __future__ import annotations

import os
from dataclasses import dataclass, field

import yaml

from planos.composicion.localizador_autocad import LocalizadorAutocad


@dataclass(frozen=True)
class AjustesLocales:
    """Ajustes de cada PC (config/local.yaml, no se sube a git)."""

    accoreconsole: str
    carpeta_cache: str
    subcarpeta_salida: str = "PLANOS-IA"
    puerto: int = 8766
    raiz_proyectos: str = ""
    rotulo: dict[str, str] = field(default_factory=dict)  # datos fijos del rótulo (diseñador, matrícula)

    @staticmethod
    def cargar(ruta: str) -> AjustesLocales:
        datos: dict = {}
        if os.path.isfile(ruta):
            with open(ruta, encoding="utf-8") as f:
                datos = yaml.safe_load(f) or {}
        cache = datos.get("carpeta_cache") or os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PlanosCype", "cache"
        )
        return AjustesLocales(
            accoreconsole=LocalizadorAutocad().localizar(str(datos.get("accoreconsole") or "")),
            carpeta_cache=cache,
            subcarpeta_salida=datos.get("subcarpeta_salida", "PLANOS-IA"),
            puerto=int(datos.get("puerto", 8766)),
            raiz_proyectos=datos.get("raiz_proyectos", ""),
            rotulo={k: str(v) for k, v in (datos.get("rotulo") or {}).items() if v is not None},
        )
