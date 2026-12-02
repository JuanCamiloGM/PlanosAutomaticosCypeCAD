from dataclasses import dataclass, field


@dataclass(frozen=True)
class DatosProyecto:
    """Datos del rótulo. Los escribe el usuario en la interfaz; nunca se copian de otro proyecto."""

    codigo: str
    lineas_proyecto: tuple[str, ...]
    anio: str
    version: str = "01"
    disenador: str = ""
    matricula_disenador: str = ""
    geotecnista: str = ""
    matricula_geotecnista: str = ""
    sufijo_codigo: str = "-SG"
    escala: str = "1:50"
    extras: dict[str, str] = field(default_factory=dict)

    @property
    def codigo_rotulo(self) -> str:
        return f"{self.codigo}{self.sufijo_codigo}"
