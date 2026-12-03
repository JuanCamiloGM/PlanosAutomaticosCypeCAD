from pydantic import BaseModel, Field


class SolicitudAnalisis(BaseModel):
    """Pedido de análisis de una carpeta de proyecto."""

    carpeta: str = Field(min_length=3, description="Carpeta del proyecto EST-XXXX")
