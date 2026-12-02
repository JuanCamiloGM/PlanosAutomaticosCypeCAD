from collections.abc import Callable

from planos.core.modelos.caja import Caja


class AgrupadorProximidad:
    """Agrupa cajas que se tocan o están a menos de 'tolerancia' (componentes conexas)."""

    def agrupar(
        self, cajas: list[Caja], tolerancia: float, compatibles: Callable[[int, int], bool] | None = None
    ) -> list[list[int]]:
        """'compatibles(i, j)' permite prohibir que dos elementos se unan aunque estén cerca."""
        n = len(cajas)
        padre = list(range(n))

        def raiz(i: int) -> int:
            while padre[i] != i:
                padre[i] = padre[padre[i]]
                i = padre[i]
            return i

        orden = sorted(range(n), key=lambda i: cajas[i].xmin)
        activos: list[int] = []
        for i in orden:
            c = cajas[i]
            activos = [j for j in activos if cajas[j].xmax + tolerancia >= c.xmin]
            for j in activos:
                if compatibles is not None and not compatibles(i, j):
                    continue
                if c.se_solapa(cajas[j], tolerancia) or self._tocan(c, cajas[j], tolerancia):
                    ri, rj = raiz(i), raiz(j)
                    if ri != rj:
                        padre[ri] = rj
            activos.append(i)
        grupos: dict[int, list[int]] = {}
        for i in range(n):
            grupos.setdefault(raiz(i), []).append(i)
        return sorted(grupos.values(), key=lambda g: min(g))

    @staticmethod
    def _tocan(a: Caja, b: Caja, tol: float) -> bool:
        return (
            a.xmin - tol <= b.xmax
            and b.xmin - tol <= a.xmax
            and a.ymin - tol <= b.ymax
            and b.ymin - tol <= a.ymax
        )
