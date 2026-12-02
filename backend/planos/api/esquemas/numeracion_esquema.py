from typing import Literal

from pydantic import BaseModel


class NumeracionEsquema(BaseModel):
    letras_en: Literal["vertical", "horizontal"]
    sentido_x: Literal["creciente", "decreciente"]
    sentido_y: Literal["creciente", "decreciente"]
