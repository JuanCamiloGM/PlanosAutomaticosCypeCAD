from __future__ import annotations

import string

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_ejes import ConfigEjes
from planos.core.modelos.eje import Eje
from planos.core.modelos.numeracion_ejes import NumeracionEjes
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion


class DetectorEjes:
    """Ejes a partir de los centros de las columnas.

    - Columnas cuyo centro coincide (dentro de la tolerancia) forman un eje.
    - Desfase: si dos ejes quedan más cerca que el ancho de una columna, se conserva el que
      tiene más columnas (regla del usuario); en empate, el primero.
    - Nombres según la numeración que eligió el usuario. Un eje a menos de 'distancia_prima'
      del anterior lleva el nombre del anterior con prima: 1, 1', 1''.
    """

    def __init__(self, config: ConfigEjes) -> None:
        self._cfg = config

    def coordenadas(self, columnas: list[Caja]) -> dict[Orientacion, list[tuple[float, int]]]:
        if not columnas:
            return {Orientacion.VERTICAL: [], Orientacion.HORIZONTAL: []}
        ancho_min = min(min(c.ancho, c.alto) for c in columnas)
        return {
            Orientacion.VERTICAL: self._agrupar([c.centro.x for c in columnas], ancho_min),
            Orientacion.HORIZONTAL: self._agrupar([c.centro.y for c in columnas], ancho_min),
        }

    def detectar(self, columnas: list[Caja], numeracion: NumeracionEjes) -> list[Eje]:
        ejes: list[Eje] = []
        for orientacion, lista in self.coordenadas(columnas).items():
            ejes += self.nombrar(orientacion, lista, numeracion)
        return ejes

    def nombrar(
        self, orientacion: Orientacion, lista: list[tuple[float, int]], numeracion: NumeracionEjes
    ) -> list[Eje]:
        orden = sorted(lista, reverse=numeracion.sentido(orientacion) is SentidoNumeracion.DECRECIENTE)
        letras = numeracion.usa_letras(orientacion)
        ejes: list[Eje] = []
        indice = -1
        base = ""
        primas = 0
        anterior: float | None = None
        for coord, n in orden:
            if anterior is not None and abs(coord - anterior) < self._cfg.distancia_prima:
                primas += 1
                nombre = base + "'" * primas
            else:
                indice += 1
                primas = 0
                base = self._letra(indice) if letras else str(indice + 1)
                nombre = base
            ejes.append(Eje(nombre, orientacion, coord, n))
            anterior = coord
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
