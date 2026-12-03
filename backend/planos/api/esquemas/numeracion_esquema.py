from typing import Literal

from pydantic import BaseModel


class NumeracionEsquema(BaseModel):
    """Numeración de ejes elegida por el usuario (validación de la web)."""

    letras_en: Literal["vertical", "horizontal"]
    sentido_x: Literal["creciente", "decreciente"]
    sentido_y: Literal["creciente", "decreciente"]
