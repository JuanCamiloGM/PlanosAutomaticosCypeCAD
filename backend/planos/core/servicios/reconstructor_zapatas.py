from __future__ import annotations

from dataclasses import dataclass

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_zapatas import ConfigZapatas
from planos.core.modelos.punto import Punto
from planos.core.modelos.segmento import Segmento
from planos.core.modelos.zapata import Zapata
from planos.core.tipos.forma_zapata import FormaZapata


@dataclass(frozen=True)
class ResultadoReconstruccion:
    zapatas: list[Zapata]
    errores: list[str]


class ReconstructorZapatas:
    """Reconstruye el rectángulo completo de cada zapata a partir del contorno partido de CYPE.

    CYPE corta el contorno donde entra una viga. Dos fragmentos del mismo borde solo se unen si
    son colineales y el hueco entre ellos queda cubierto por una viga (caras de viga que pasan
    justo por los extremos del hueco). Así nunca se unen dos zapatas vecinas alineadas.
    Resultado válido solo si todos los segmentos quedan sobre el borde del rectángulo y el
    rectángulo contiene al menos una columna. Si no, se reporta error y no se inventa nada.
    """

    def __init__(self, config: ConfigZapatas, hueco_maximo: float = 0.9) -> None:
        self._cfg = config
        self._hueco_maximo = hueco_maximo

    def reconstruir(
        self,
        segmentos: list[Segmento],
        columnas: dict[str, Caja],
        caras_vigas: list[Segmento],
    ) -> ResultadoReconstruccion:
        tol = self._cfg.tolerancia_colinealidad
        n = len(segmentos)
        padre = list(range(n))

        def raiz(i: int) -> int:
            while padre[i] != i:
                padre[i] = padre[padre[i]]
                i = padre[i]
            return i

        def unir(i: int, j: int) -> None:
            ri, rj = raiz(i), raiz(j)
            if ri != rj:
                padre[ri] = rj

        for i in range(n):
            for j in range(i + 1, n):
                if self._comparten_extremo(segmentos[i], segmentos[j], tol) or self._hueco_de_viga(
                    segmentos[i], segmentos[j], caras_vigas, tol
                ):
                    unir(i, j)

        componentes: dict[int, list[int]] = {}
        for i in range(n):
            componentes.setdefault(raiz(i), []).append(i)

        zapatas: list[Zapata] = []
        errores: list[str] = []
        for indices in componentes.values():
            segs = [segmentos[i] for i in indices]
            caja = Caja.de_puntos([p for s in segs for p in (s.a, s.b)])
            if caja.ancho < 0.2 or caja.alto < 0.2:
                errores.append(f"Contorno demasiado pequeño en {self._txt(caja)}: no se trata como zapata")
                continue
            fuera = [s for s in segs if not self._sobre_borde(s, caja, tol)]
            if fuera:
                errores.append(
                    f"Contorno no rectangular en {self._txt(caja)} ({len(fuera)} segmentos fuera del borde): "
                    "solo se admiten zapatas cuadradas o rectangulares"
                )
                continue
            dentro = sorted(
                (nombre for nombre, c in columnas.items() if caja.contiene_punto(c.centro, tol)),
                key=self._clave_columna,
            )
            if not dentro:
                errores.append(f"Contorno en {self._txt(caja)} sin columna dentro: no se completa")
                continue
            faltante = self._perimetro_sin_cubrir(segs, caja, tol)
            if faltante > 4 * self._hueco_maximo:
                errores.append(
                    f"Zapata {'='.join(dentro)}: falta demasiado contorno ({faltante:.2f} m) para completarla con seguridad"
                )
                continue
            forma = (
                FormaZapata.CUADRADA
                if abs(caja.ancho - caja.alto) <= self._cfg.tolerancia_cuadrada
                else FormaZapata.RECTANGULAR
            )
            zapatas.append(
                Zapata("=".join(dentro), caja, forma, tuple(sorted({s.id_origen for s in segs})))
            )
        zapatas.sort(key=lambda z: self._clave_columna(z.etiqueta.split("=")[0]))
        return ResultadoReconstruccion(zapatas, errores)

    @staticmethod
    def _clave_columna(nombre: str) -> tuple:
        digitos = "".join(ch for ch in nombre if ch.isdigit())
        return (int(digitos) if digitos else 10**9, nombre)

    @staticmethod
    def _txt(c: Caja) -> str:
        return f"({c.xmin:.2f}, {c.ymin:.2f})–({c.xmax:.2f}, {c.ymax:.2f})"

    @staticmethod
    def _comparten_extremo(s: Segmento, t: Segmento, tol: float) -> bool:
        return any(p.cerca(q, tol) for p in (s.a, s.b) for q in (t.a, t.b))

    def _hueco_de_viga(self, s: Segmento, t: Segmento, caras: list[Segmento], tol: float) -> bool:
        """Hay un hueco recto (horizontal o vertical) entre un extremo de s y uno de t, de ancho
        menor o igual al máximo, a lo largo de un borde, y una viga lo atraviesa."""
        for p in (s.a, s.b):
            for q in (t.a, t.b):
                if abs(p.y - q.y) <= tol and 0 < abs(p.x - q.x) <= self._hueco_maximo:
                    if not (s.es_horizontal(tol) or t.es_horizontal(tol)):
                        continue
                    if self._cara_vertical_en(p.x, p.y, caras, tol) and self._cara_vertical_en(
                        q.x, q.y, caras, tol
                    ):
                        return True
                if abs(p.x - q.x) <= tol and 0 < abs(p.y - q.y) <= self._hueco_maximo:
                    if not (s.es_vertical(tol) or t.es_vertical(tol)):
                        continue
                    if self._cara_horizontal_en(p.y, p.x, caras, tol) and self._cara_horizontal_en(
                        q.y, q.x, caras, tol
                    ):
                        return True
        return False

    @staticmethod
    def _cara_vertical_en(x: float, y: float, caras: list[Segmento], tol: float) -> bool:
        """Hay una cara de viga que cruza el borde horizontal en (x, y): debe ir más vertical que horizontal."""
        for c in caras:
            if abs(c.b.x - c.a.x) >= abs(c.b.y - c.a.y):
                continue
            if ReconstructorZapatas._pasa_por(c, Punto(x, y), tol * 5):
                return True
        return False

    @staticmethod
    def _cara_horizontal_en(y: float, x: float, caras: list[Segmento], tol: float) -> bool:
        """Hay una cara de viga que cruza el borde vertical en (x, y): debe ir más horizontal que vertical."""
        for c in caras:
            if abs(c.b.y - c.a.y) >= abs(c.b.x - c.a.x):
                continue
            if ReconstructorZapatas._pasa_por(c, Punto(x, y), tol * 5):
                return True
        return False

    @staticmethod
    def _pasa_por(seg: Segmento, p: Punto, tol: float) -> bool:
        dx, dy = seg.b.x - seg.a.x, seg.b.y - seg.a.y
        largo2 = dx * dx + dy * dy
        if largo2 == 0:
            return seg.a.cerca(p, tol)
        t = ((p.x - seg.a.x) * dx + (p.y - seg.a.y) * dy) / largo2
        # La cara puede terminar en el borde de la zapata o atravesarlo.
        if t < -tol or t > 1 + tol:
            return False
        proy = Punto(seg.a.x + t * dx, seg.a.y + t * dy)
        return proy.cerca(p, tol)

    @staticmethod
    def _sobre_borde(s: Segmento, c: Caja, tol: float) -> bool:
        def en_borde(p: Punto) -> bool:
            return c.contiene_punto(p, tol) and (
                abs(p.x - c.xmin) <= tol
                or abs(p.x - c.xmax) <= tol
                or abs(p.y - c.ymin) <= tol
                or abs(p.y - c.ymax) <= tol
            )

        if not (en_borde(s.a) and en_borde(s.b)):
            return False
        mismo_lado = (
            (abs(s.a.x - c.xmin) <= tol and abs(s.b.x - c.xmin) <= tol)
            or (abs(s.a.x - c.xmax) <= tol and abs(s.b.x - c.xmax) <= tol)
            or (abs(s.a.y - c.ymin) <= tol and abs(s.b.y - c.ymin) <= tol)
            or (abs(s.a.y - c.ymax) <= tol and abs(s.b.y - c.ymax) <= tol)
        )
        return mismo_lado or s.longitud <= tol

    @staticmethod
    def _perimetro_sin_cubrir(segs: list[Segmento], c: Caja, tol: float) -> float:
        cubierto = sum(s.longitud for s in segs)
        return max(0.0, 2 * (c.ancho + c.alto) - cubierto)
