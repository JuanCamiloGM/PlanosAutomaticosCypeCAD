from pydantic import BaseModel, Field


class SolicitudAnalisis(BaseModel):
    carpeta: str = Field(min_length=3, description="Carpeta del proyecto EST-XXXX")
