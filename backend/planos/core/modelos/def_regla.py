from dataclasses import dataclass

from planos.core.tipos.severidad import Severidad


@dataclass(frozen=True)
class DefRegla:
    """Una regla acordada con el usuario (config/catalogos/reglas.yaml)."""

    id: str
    titulo: str
    severidad: Severidad
    automatica: bool
    origen: str = ""
