from __future__ import annotations

from collections import Counter

from planos.core.modelos.despiece_columna import DespieceColumna
from planos.core.modelos.seccion_columna import SeccionColumna


class SelectorSeccionesColumna:
    """De todas las secciones de una columna, una por cada armado distinto. CYPE repite la misma
    sección en cada piso; en la entrega va una sola vez, salvo que de verdad cambie."""

    def distintas(self, despiece: DespieceColumna) -> list[SeccionColumna]:
        """La representante es la más baja de las que tienen la separación de estribos más común. El
        corte dentro de la zapata (bajo la base) solo se usa si no hay otro igual en la columna."""
        grupos: dict[tuple[str, ...], list[SeccionColumna]] = {}
        for s in despiece.secciones:
            grupos.setdefault(s.firma, []).append(s)
        elegidas = []
        for todos in grupos.values():
            grupo = [s for s in todos if s.y_corte > despiece.y_base] or todos
            comun = Counter(s.separacion for s in grupo).most_common(1)[0][0]
            elegidas.append(min((s for s in grupo if s.separacion == comun), key=lambda s: s.y_corte))
        return sorted(elegidas, key=lambda s: s.y_corte)

    def separacion_variable(self, despiece: DespieceColumna) -> bool:
        """La sección escribe una sola separación: hay que aclararlo si el alzado tiene otra."""
        escritas = {s.separacion for s in self.distintas(despiece) if s.separacion}
        return len(escritas | set(despiece.separaciones_alzado)) > 1
