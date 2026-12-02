from __future__ import annotations

import string

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_ejes import ConfigEjes
from planos.core.modelos.eje import Eje
from planos.core.tipos.orientacion import Orientacion


class DetectorEjes:
    """Ejes a partir de los centros de las columnas.

    Columnas cuyo centro coincide (dentro de la tolerancia) forman un eje. Si dos ejes quedan
    más cerca que el ancho de una columna (desfase), se conserva el que tiene más columnas
    (regla del usuario); en empate, el primero.
    """

    def __init__(self, config: ConfigEjes) -> None:
        self._cfg = config

    def detectar(self, columnas: list[Caja]) -> list[Eje]:
        if not columnas:
            return []
        ancho_min = min(min(c.ancho, c.alto) for c in columnas)
        verticales = self._agrupar([c.centro.x for c in columnas], ancho_min)
        horizontales = self._agrupar([c.centro.y for c in columnas], ancho_min)
        ejes = [
            Eje(self._letra(i), Orientacion.VERTICAL, coord, n)
            for i, (coord, n) in enumerate(sorted(verticales))
        ]
        orden_h = sorted(horizontales, reverse=not self._cfg.numeros_de_abajo_hacia_arriba)
        ejes += [
            Eje(str(i + 1), Orientacion.HORIZONTAL, coord, n) for i, (coord, n) in enumerate(orden_h)
        ]
        return ejes

    def _agrupar(self, valores: list[float], ancho_min: float) -> list[tuple[float, int]]:
        tol = self._cfg.tolerancia_agrupacion
        grupos: list[list[float]] = []
        for v in sorted(valores):
            if grupos and v - grupos[-1][-1] <= tol:
                grupos[-1].append(v)
            else:
                grupos.append([v])
        candidatos = [(self._representativo(g), len(g)) for g in grupos if len(g) >= self._cfg.min_columnas]
        # Desfase: dos ejes más cerca que el ancho de una columna -> queda el de más columnas.
        resultado: list[tuple[float, int]] = []
        for coord, n in candidatos:
            if resultado and coord - resultado[-1][0] < ancho_min:
                if n > resultado[-1][1]:
                    resultado[-1] = (coord, n)
                continue
            resultado.append((coord, n))
        return resultado

    @staticmethod
    def _representativo(grupo: list[float]) -> float:
        """El valor que más se repite (redondeado a mm); en empate, la mediana."""
        conteo: dict[float, int] = {}
        for v in grupo:
            conteo[round(v, 3)] = conteo.get(round(v, 3), 0) + 1
        maximo = max(conteo.values())
        modas = sorted(k for k, n in conteo.items() if n == maximo)
        return modas[len(modas) // 2]

    @staticmethod
    def _letra(i: int) -> str:
        letras = string.ascii_uppercase
        return letras[i] if i < len(letras) else letras[i // len(letras) - 1] + letras[i % len(letras)]
