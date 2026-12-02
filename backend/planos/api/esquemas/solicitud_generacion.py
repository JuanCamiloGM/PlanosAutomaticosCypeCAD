from pydantic import BaseModel

from planos.api.esquemas.numeracion_esquema import NumeracionEsquema
from planos.api.esquemas.placa_esquema import PlacaEsquema
from planos.api.esquemas.rotulo_esquema import RotuloEsquema


class SolicitudGeneracion(BaseModel):
    carpeta: str
    rotulo: RotuloEsquema
    numeracion: NumeracionEsquema
    placas: list[PlacaEsquema] = []
