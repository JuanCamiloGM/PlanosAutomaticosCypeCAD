from __future__ import annotations

import re

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaOrdenHojas(IReglaVerificable):
    """HOJ-04: cimentación primero, luego plantas de menor a mayor nivel, luego vigas por piso y
    número, leyendo las hojas en orden y cada hoja de arriba hacia abajo y de izquierda a derecha."""

    id = "HOJ-04"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        tipos = list(TipoBloque)
        secuencia = self._lectura(ctx)
        fallas = []
        for a, b in zip(secuencia, secuencia[1:]):
            if tipos.index(b.tipo) < tipos.index(a.tipo):
                fallas.append(f"'{b.etiqueta}' ({b.tipo.value}) va después de '{a.etiqueta}' ({a.tipo.value})")
        plantas = [b for b in secuencia if b.tipo is TipoBloque.PLANTA_PISO]
        niveles = [self._nivel(b.etiqueta) for b in plantas]
        for (pa, na), (pb, nb) in zip(zip(plantas, niveles), zip(plantas[1:], niveles[1:])):
            if na is not None and nb is not None and nb < na:
                fallas.append(f"La planta {pb.etiqueta} va después de {pa.etiqueta}")
        return ResultadoRegla.de(fallas, len(secuencia))

    def _lectura(self, ctx: ContextoEjecucion) -> list[Bloque]:
        """Cada hoja se lee por filas: un bloque está en la fila si se superpone en altura con ella
        (en una fila no coinciden los bordes: los despieces se alinean por el eje y las zapatas
        altas bajan más que los VCIM de al lado)."""
        orden = []
        for i in range(len(ctx.hojas)):
            bloques = sorted((b for b in ctx.bloques if b.hoja == i and b.ids), key=lambda b: -b.caja.ymax)
            filas: list[list[Bloque]] = []
            for b in bloques:
                fila = next((f for f in filas if self._misma_fila(f, b)), None)
                if fila is None:
                    filas.append([b])
                else:
                    fila.append(b)
            orden += [b for fila in filas for b in sorted(fila, key=lambda k: k.caja.xmin)]
        return orden

    @staticmethod
    def _misma_fila(fila: list[Bloque], b: Bloque) -> bool:
        techo = max(x.caja.ymax for x in fila)
        piso = min(x.caja.ymin for x in fila)
        # Las filas del acomodo nunca se superponen en altura: tocar la franja ya es estar en ella.
        return min(techo, b.caja.ymax) - max(piso, b.caja.ymin) > 0.01

    @staticmethod
    def _nivel(etiqueta: str) -> float | None:
        m = re.search(r"N\s*([+-]?\d+(?:[.,]\d+)?)", etiqueta)
        return float(m.group(1).replace(",", ".")) if m else None
