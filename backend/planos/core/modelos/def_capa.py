from dataclasses import dataclass, field


@dataclass(frozen=True)
class DefCapa:
    """Definición de una capa del estándar (config/catalogos/capas.yaml)."""

    nombre: str
    color: int
    tipo_linea: str = "Continuous"
    grosor_mm: float | None = None
    no_imprimir: bool = False
    agentes: tuple[str, ...] = field(default_factory=tuple)
    uso: str = ""

    def permite(self, agente: str) -> bool:
        return "todos" in self.agentes or agente in self.agentes
