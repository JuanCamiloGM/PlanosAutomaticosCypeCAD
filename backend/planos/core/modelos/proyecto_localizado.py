from dataclasses import dataclass, field


@dataclass(frozen=True)
class ProyectoLocalizado:
    """Lo que se encontró en la carpeta de un proyecto EST-XXXX."""

    carpeta: str
    codigo: str
    nombre: str
    carpeta_modelo: str | None
    dwgs: tuple[str, ...] = field(default_factory=tuple)
    memoria_pdf: str | None = None
    avisos: tuple[str, ...] = field(default_factory=tuple)
