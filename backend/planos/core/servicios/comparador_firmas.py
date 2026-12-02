from __future__ import annotations

from collections import defaultdict

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.punto import Punto


class ComparadorFirmas:
    """Compara dos dibujos por contenido: tipo, capa, texto y posición (con tolerancia).

    Se usa para comprobar que el DWG guardado por AutoCAD contiene exactamente lo que se armó.
    Textos, cotas y achurados se comparan sin posición: AutoCAD recalcula su punto de inserción.
    """

    def __init__(self, tolerancia: float = 0.002) -> None:
        self._tol = tolerancia

    def diferencias(self, a: IDocumentoDibujo, b: IDocumentoDibujo) -> tuple[int, int, list[str]]:
        fa, fb = self._firmas(a), self._firmas(b)
        solo_a = solo_b = 0
        ejemplos: list[str] = []
        for clave in set(fa) | set(fb):
            pa, pb = list(fa.get(clave, [])), list(fb.get(clave, []))
            sobrantes_a = []
            for p in pa:
                par = next((i for i, q in enumerate(pb) if self._iguales(p, q)), None)
                if par is None:
                    sobrantes_a.append(p)
                else:
                    pb.pop(par)
            solo_a += len(sobrantes_a)
            solo_b += len(pb)
            ejemplos += [f"solo en armado: {clave} {p}" for p in sobrantes_a[:2]]
            ejemplos += [f"solo en guardado: {clave} {p}" for p in pb[:2]]
        return solo_a, solo_b, ejemplos[:10]

    def _iguales(self, p: Punto | None, q: Punto | None) -> bool:
        if p is None or q is None:
            return p is None and q is None
        return p.cerca(q, self._tol)

    @staticmethod
    def _firmas(doc: IDocumentoDibujo) -> dict[tuple, list[Punto | None]]:
        firmas: dict[tuple, list[Punto | None]] = defaultdict(list)
        for e in doc.entidades():
            sin_posicion = e.tipo.es_texto or e.tipo.value in ("cota", "achurado")
            pos = None if sin_posicion or not e.puntos else e.puntos[0]
            firmas[(e.tipo.value, e.capa, e.texto or "")].append(pos)
        return firmas
