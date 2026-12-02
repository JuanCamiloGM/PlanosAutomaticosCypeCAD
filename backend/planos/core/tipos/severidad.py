from enum import Enum


class Severidad(Enum):
    """Gravedad de un hallazgo del reporte."""

    INFO = "info"
    AVISO = "aviso"
    ERROR = "error"
    CRITICO = "critico"

    @property
    def peso(self) -> int:
        return {"info": 0, "aviso": 1, "error": 2, "critico": 3}[self.value]
