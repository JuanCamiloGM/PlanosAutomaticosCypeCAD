from dataclasses import dataclass


@dataclass(frozen=True)
class TramoBarra:
    """Un grupo de barras iguales del despiece de una columna ("7#4 L=775"), con sus alturas."""

    cantidad: int
    diametro: str  # p. ej. "#4"
    alturas: tuple[float, ...]  # de cada vértice, en orden

    @property
    def y_min(self) -> float:
        return min(self.alturas)

    @property
    def y_max(self) -> float:
        return max(self.alturas)

    def cruces(self, y: float) -> int:
        """Cuántas veces pasa por esa altura (un gancho largo devuelto pasa dos veces)."""
        return sum((a - y) * (b - y) < 0 for a, b in zip(self.alturas, self.alturas[1:]))
