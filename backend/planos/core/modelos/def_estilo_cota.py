from dataclasses import dataclass, field


@dataclass(frozen=True)
class DefEstiloCota:
    """Estilo de cota. 'variables' son las variables DIM* de AutoCAD (dimtxt, dimasz, ...)."""

    nombre: str
    estilo_texto: str
    variables: dict[str, float | int | str] = field(default_factory=dict)
