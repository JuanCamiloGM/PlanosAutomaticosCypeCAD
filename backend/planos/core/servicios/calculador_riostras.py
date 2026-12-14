from __future__ import annotations

import math


class CalculadorRiostras:
    """Ubica las riostras de un paño: el menor número que deja todas las separaciones (entre
    riostras y desde cada cara de viga) dentro del máximo, repartidas por igual."""

    def __init__(self, factor_espesor: float, separacion_maxima: float) -> None:
        self._factor = factor_espesor
        self._maxima = separacion_maxima

    def separacion_maxima(self, espesor_placa: float) -> float:
        return min(self._factor * espesor_placa, self._maxima)

    def posiciones(self, desde: float, hasta: float, espesor_placa: float, ancho: float) -> list[tuple[float, float]]:
        """Bordes (inicio, fin) de cada riostra a lo largo de la luz [desde, hasta]."""
        luz = hasta - desde
        smax = self.separacion_maxima(espesor_placa)
        if luz <= smax + 1e-9 or smax <= ancho:
            return []
        n = math.ceil((luz - smax) / (smax + ancho) - 1e-9)  # riostras necesarias
        while (luz - n * ancho) / (n + 1) > smax + 1e-9:
            n += 1
        libre = (luz - n * ancho) / (n + 1)
        return [(desde + (k + 1) * libre + k * ancho, desde + (k + 1) * libre + (k + 1) * ancho) for k in range(n)]
