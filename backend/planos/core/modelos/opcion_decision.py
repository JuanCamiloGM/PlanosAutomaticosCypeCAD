from dataclasses import dataclass


@dataclass(frozen=True)
class OpcionDecision:
    """Una respuesta posible. 'excluir' son los marcos de CYPE que esa opción deja fuera."""

    id: str
    etiqueta: str
    excluir: tuple[str, ...] = ()
