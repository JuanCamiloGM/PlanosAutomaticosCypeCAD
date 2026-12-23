from __future__ import annotations

import re
from collections import Counter

from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.tramo_barra import TramoBarra


class CalculadorBarrasColumna:
    """Descuenta los traslapos de una sección, con las barras que CYPE dibuja al lado del alzado.

    En la zona de traslapo la sección muestra a la vez la barra que termina y la que sigue, y
    parece que hubiera más refuerzo (14#5 se ve como 21#5)."""

    TOL = 0.05
    TOL_REMATE = 0.10  # dos barras que terminan juntas arriba no se traslapan
    _ROTULO = re.compile(r"^(\d+)(#\S+)\s+L=")
    _TOTAL = re.compile(r"^(\d+)(#\S+)$")

    def __init__(self, cype: ConfigCype) -> None:
        self._cype = cype

    def tramos(self, vista: list[EntidadDibujo], x_cuerpo: float) -> list[TramoBarra]:
        """Une cada barra dibujada a la derecha del alzado con su rótulo, el más cercano de su diámetro."""
        prefijo = self._cype.prefijo_barras_columna
        barras = [e for e in vista if e.capa.startswith(prefijo) and not e.tipo.es_texto and e.caja.xmin > x_cuerpo]
        rotulos = [(m, e) for e in vista if e.tipo.es_texto and (m := self._ROTULO.match(e.texto_plano.strip()))]
        pares = sorted(
            (self._distancia(r, b), i, j)
            for i, (m, r) in enumerate(rotulos) for j, b in enumerate(barras) if b.capa == prefijo + m.group(2)
        )
        usados: set[int] = set()
        usadas: set[int] = set()
        tramos = []
        for _, i, j in pares:
            if i not in usados and j not in usadas:
                usados.add(i)
                usadas.add(j)
                m = rotulos[i][0]
                tramos.append(TramoBarra(int(m.group(1)), m.group(2), tuple(p.y for p in barras[j].puntos)))
        return tramos

    def sin_traslapo(self, firma: tuple[str, ...], tramos: list[TramoBarra], y: float) -> tuple[str, ...]:
        """La firma con las barras que de verdad necesita ese corte. Si la cuenta no da igual a lo
        que escribió CYPE, se devuelve la firma como está: ante la duda no se descarta nada."""
        escritas = {m.group(2): int(m.group(1)) for p in firma if (m := self._TOTAL.match(p))}
        dibujadas: Counter[str] = Counter()
        netas: Counter[str] = Counter()
        for t in tramos:
            if veces := t.cruces(y):
                dibujadas[t.diametro] += t.cantidad * veces
                if not self._reemplazada(t, tramos, y):
                    netas[t.diametro] += t.cantidad
        if not escritas or dibujadas != Counter(escritas) or not netas:
            return firma
        otras = [p for p in firma if not self._TOTAL.match(p)]
        return tuple(sorted(otras + [f"{n}{d}" for d, n in netas.items()]))

    def _reemplazada(self, barra: TramoBarra, tramos: list[TramoBarra], y: float) -> bool:
        """A esa altura ya arrancó la barra que la continúa: la última que empieza antes de que
        esta termine y sigue más arriba (del mismo diámetro, si hay)."""
        siguen = [t for t in tramos if barra.y_min + self.TOL < t.y_min < barra.y_max
                  and t.y_max > barra.y_max + self.TOL_REMATE]
        siguen = [t for t in siguen if t.diametro == barra.diametro] or siguen
        return bool(siguen) and max(t.y_min for t in siguen) < y

    @staticmethod
    def _distancia(rotulo: EntidadDibujo, barra: EntidadDibujo) -> float:
        r, b = rotulo.caja.centro, barra.caja
        return abs(r.x - b.xmin) + max(0.0, b.ymin - r.y, r.y - b.ymax)
