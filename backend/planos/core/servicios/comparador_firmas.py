from __future__ import annotations

from collections import Counter

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo


class ComparadorFirmas:
    """Compara dos dibujos por contenido (tipo, capa, texto, posición redondeada).

    Se usa para comprobar que el DWG guardado por AutoCAD contiene exactamente lo que se armó.
    """

    def __init__(self, decimales: int = 3) -> None:
        self._dec = decimales

    def diferencias(self, a: IDocumentoDibujo, b: IDocumentoDibujo) -> tuple[int, int, list[str]]:
        fa, fb = self._firmas(a), self._firmas(b)
        solo_a, solo_b = fa - fb, fb - fa
        ejemplos = [f"solo en armado: {k}" for k in list(solo_a)[:5]]
        ejemplos += [f"solo en guardado: {k}" for k in list(solo_b)[:5]]
        return sum(solo_a.values()), sum(solo_b.values()), ejemplos

    def _firmas(self, doc: IDocumentoDibujo) -> Counter:
        firmas: Counter = Counter()
        for e in doc.entidades():
            ancla = e.puntos[0] if e.puntos else None
            pos = (round(ancla.x, self._dec), round(ancla.y, self._dec)) if ancla else None
            # Textos, cotas y achurados: AutoCAD recalcula su punto de inserción al guardar.
            sin_posicion = e.tipo.es_texto or e.tipo.value in ("cota", "achurado")
            firmas[(e.tipo.value, e.capa, e.texto or "", None if sin_posicion else pos)] += 1
        return firmas
