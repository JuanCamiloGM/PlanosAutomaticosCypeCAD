from enum import Enum


class OrigenDecision(Enum):
    """Quién propuso o tomó una decisión (queda en el reporte)."""

    REGLA = "regla"
    IA = "ia"
    USUARIO = "usuario"
