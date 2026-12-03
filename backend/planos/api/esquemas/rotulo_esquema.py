from pydantic import BaseModel, Field


class RotuloEsquema(BaseModel):
    """Datos del rótulo (validación de la web)."""

    codigo: str = Field(pattern=r"^EST-\d{3,5}$")
    lineas_proyecto: list[str] = Field(min_length=1, max_length=6)
    anio: str = Field(pattern=r"^\d{4}$")
    version: str = "01"
    disenador: str = ""
    matricula_disenador: str = ""
    geotecnista: str = ""
    matricula_geotecnista: str = ""
    nivel_cimentacion: str = ""
