from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.tipos.tipo_entidad import TipoEntidad


class EmparejadorColumnas:
    """Asocia cada contorno de columna con su nombre (texto más cercano, sin repetir)."""

    def __init__(self, distancia_maxima: float = 1.5) -> None:
        self._max = distancia_maxima

    def emparejar(
        self, contornos: list[EntidadDibujo], nombres: list[EntidadDibujo]
    ) -> tuple[dict[str, Caja], list[str]]:
        cajas = [
            c.caja for c in contornos
            if c.tipo in (TipoEntidad.POLILINEA, TipoEntidad.CIRCULO) and c.caja is not None
        ]
        textos = [(t.texto_plano, t.puntos[0]) for t in nombres if t.tipo.es_texto and t.puntos]
        pares = sorted(
            (self._dist(c, p), i, j)
            for i, c in enumerate(cajas)
            for j, (_, p) in enumerate(textos)
        )
        usadas_c: set[int] = set()
        usados_t: set[int] = set()
        resultado: dict[str, Caja] = {}
        problemas: list[str] = []
        for d, i, j in pares:
            if d > self._max or i in usadas_c or j in usados_t:
                continue
            nombre = textos[j][0]
            if nombre in resultado:
                problemas.append(f"Nombre de columna repetido: {nombre}")
                continue
            resultado[nombre] = cajas[i]
            usadas_c.add(i)
            usados_t.add(j)
        sin_nombre = len(cajas) - len(usadas_c)
        if sin_nombre:
            problemas.append(f"{sin_nombre} columnas sin nombre asociado")
        return resultado, problemas

    @staticmethod
    def _dist(c: Caja, p: Punto) -> float:
        dx = max(c.xmin - p.x, 0.0, p.x - c.xmax)
        dy = max(c.ymin - p.y, 0.0, p.y - c.ymax)
        return (dx * dx + dy * dy) ** 0.5

    @staticmethod
    def _factor_escala(a: dict[str, Caja], b: dict[str, Caja]) -> float | None:
        """Si las columnas con el mismo nombre tienen todas la misma proporción de tamaño y de
        separación, los dibujos están a distinta escala: devuelve ese factor."""
        comunes = sorted(set(a) & set(b))
        if len(comunes) < 2:
            return None
        razones = sorted(a[n].ancho / b[n].ancho for n in comunes if b[n].ancho > 0)
        if not razones:
            return None
        mediana = razones[len(razones) // 2]
        if abs(mediana - 1) < 0.05:
            return None
        n0, n1 = comunes[0], comunes[-1]
        da = a[n0].centro.distancia(a[n1].centro)
        db = b[n0].centro.distancia(b[n1].centro)
        if db == 0 or abs(da / db - mediana) > 0.05 * mediana:
            return None
        return mediana

    @staticmethod
    def traslacion_comun(
        a: dict[str, Caja], b: dict[str, Caja], tolerancia: float
    ) -> tuple[tuple[float, float] | None, list[str], int]:
        """Traslación que lleva las columnas de 'b' sobre las de 'a'.

        Se busca por geometría (no por nombres, que CYPE a veces pone lejos de su columna):
        la traslación que hace coincidir más centros de columnas de igual sección. Se exige
        que coincidan al menos 3 columnas y la mitad de las del dibujo menor; si no, los dos
        dibujos son de versiones distintas del modelo y se devuelve None.
        Las columnas que no coinciden y los nombres que no corresponden se informan."""
        lista_a, lista_b = list(a.items()), list(b.items())
        if not lista_a or not lista_b:
            return None, ["No hay columnas en alguno de los dos dibujos"], 0

        def misma_seccion(ca: Caja, cb: Caja) -> bool:
            # Solo se compara el centro: la sección puede cambiar de un nivel a otro.
            return True

        mejor: list[tuple[str, str]] = []
        mejor_t = (0.0, 0.0)
        for _, ca in lista_a:
            for _, cb in lista_b:
                if not misma_seccion(ca, cb):
                    continue
                dx, dy = ca.centro.x - cb.centro.x, ca.centro.y - cb.centro.y
                pares = []
                usados: set[str] = set()
                for nb, xb in lista_b:
                    for na, xa in lista_a:
                        if na in usados or not misma_seccion(xa, xb):
                            continue
                        if abs(xa.centro.x - xb.centro.x - dx) <= tolerancia and abs(xa.centro.y - xb.centro.y - dy) <= tolerancia:
                            pares.append((na, nb))
                            usados.add(na)
                            break
                if len(pares) > len(mejor):
                    mejor, mejor_t = pares, (dx, dy)
        minimo = min(len(lista_a), len(lista_b))
        requerido = max(min(3, minimo), (minimo + 1) // 2)
        if len(mejor) < requerido:
            problemas = [f"Solo {len(mejor)} de {minimo} columnas coinciden en posición"]
            factor = EmparejadorColumnas._factor_escala(a, b)
            if factor is not None:
                problemas.append(
                    f"Los dos dibujos están a distinta escala (factor {factor:.2f}): no se pueden combinar sin "
                    "escalar el dibujo de CYPE. Reexporte ambos a la misma escala (1:50)."
                )
            return None, problemas, len(mejor)
        dx = sum(a[na].centro.x - b[nb].centro.x for na, nb in mejor) / len(mejor)
        dy = sum(a[na].centro.y - b[nb].centro.y for na, nb in mejor) / len(mejor)
        problemas = [f"La columna {nb} quedó sobre {na}: los nombres no coinciden" for na, nb in mejor if na != nb]
        problemas += [
            f"{na}: cambia de sección ({a[na].ancho:.2f}x{a[na].alto:.2f} / {b[nb].ancho:.2f}x{b[nb].alto:.2f})"
            for na, nb in mejor
            if abs(a[na].ancho - b[nb].ancho) > tolerancia or abs(a[na].alto - b[nb].alto) > tolerancia
        ]
        emparejadas_b = {nb for _, nb in mejor}
        problemas += [f"{nb} no coincide con ninguna columna (otra sección o posición en ese nivel)" for nb, _ in lista_b if nb not in emparejadas_b]
        return (dx, dy), problemas, len(mejor)
