from dataclasses import dataclass, field


@dataclass(frozen=True)
class ParametrosDiseno:
    """Valores leídos de la memoria de cálculo. 'faltantes' son campos que no se encontraron."""

    valores: dict[str, str] = field(default_factory=dict)
    faltantes: tuple[str, ...] = field(default_factory=tuple)
    fuente: str = ""

    def valor(self, campo: str) -> str | None:
        return self.valores.get(campo)
