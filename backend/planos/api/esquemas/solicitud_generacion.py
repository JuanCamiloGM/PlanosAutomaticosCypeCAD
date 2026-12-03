from pydantic import BaseModel

from planos.api.esquemas.numeracion_esquema import NumeracionEsquema
from planos.api.esquemas.placa_esquema import PlacaEsquema
from planos.api.esquemas.rotulo_esquema import RotuloEsquema


class SolicitudGeneracion(BaseModel):
    """Pedido de generación desde la web (se convierte con LectorSolicitud)."""

    carpeta: str
    rotulo: RotuloEsquema
    numeracion: NumeracionEsquema
    placas: list[PlacaEsquema] = []
    respuestas: dict[str, str] = {}  # clave de decisión -> id de la opción elegida
