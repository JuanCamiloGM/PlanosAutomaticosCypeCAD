from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Portico:
    """Un pórtico del despiece de vigas de CYPE.

    es_metalico: todas sus vigas son perfiles de acero (se eliminan por regla del usuario).
    es_mixto: tiene vigas de concreto y de acero (no se puede separar sin desarmar el dibujo).
    sin_dibujo: CYPE dejó solo la etiqueta (p. ej. superpuesta a la de otro pórtico).
    """

    etiqueta: str
    ids: tuple[str, ...]
    vigas: tuple[str, ...]
    es_metalico: bool = False
    es_mixto: bool = False
    sin_dibujo: bool = False
