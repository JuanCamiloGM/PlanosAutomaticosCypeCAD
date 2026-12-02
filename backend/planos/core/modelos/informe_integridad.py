from dataclasses import dataclass, field


@dataclass
class InformeIntegridad:
    """Resultado de comparar el dibujo de salida contra los DWG de CYPE."""

    entidades_cype_verificadas: int = 0
    entidades_agentes_verificadas: int = 0
    diferencias: list[str] = field(default_factory=list)
    advertencias: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.diferencias
