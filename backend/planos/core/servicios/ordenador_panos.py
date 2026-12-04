from __future__ import annotations

from collections.abc import Callable

from planos.core.modelos.punto import Punto


class OrdenadorPanos:
    """Numera los paños de una planta de arriba hacia abajo y de izquierda a derecha.

    Las filas se forman agrupando paños cuya parte alta está a menos de `tolerancia_fila`; así el
    número no depende de dónde quedó la planta en la hoja (moverla no cambia la numeración) y el
    usuario puede decir "el paño 19 es la escalera" mirando la imagen del análisis.
    """

    def __init__(self, tolerancia_fila: float = 0.5) -> None:
        self._tol = tolerancia_fila

    def ordenar(
        self, panos: list[list[Punto]], a_origen: Callable[[Punto], Punto] | None = None
    ) -> list[list[Punto]]:
        """`a_origen` lleva cada punto a las coordenadas del DWG de CYPE (para numerar igual que
        en el análisis aunque la planta se haya movido)."""
        conv = a_origen or (lambda p: p)
        claves = []
        for pano in panos:
            pts = [conv(p) for p in pano]
            claves.append((max(p.y for p in pts), min(p.x for p in pts), pano))
        claves.sort(key=lambda c: -c[0])
        filas: list[list[tuple[float, float, list[Punto]]]] = []
        for c in claves:
            if filas and filas[-1][0][0] - c[0] <= self._tol:
                filas[-1].append(c)
            else:
                filas.append([c])
        return [c[2] for fila in filas for c in sorted(fila, key=lambda k: k[1])]
