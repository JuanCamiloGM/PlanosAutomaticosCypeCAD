from typing import Literal

from pydantic import BaseModel, Field


class PlacaEsquema(BaseModel):
    nivel: str
    ancho_vigueta: float = Field(gt=0, description="m")
    altura_placa: float = Field(gt=0, description="m")
    separacion_ejes: float = Field(gt=0, description="m")
    orientacion: Literal["horizontal", "vertical"]
