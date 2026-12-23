from __future__ import annotations

import re

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.despiece_columna import DespieceColumna
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.seccion_columna import SeccionColumna
from planos.core.modelos.tramo_barra import TramoBarra
from planos.core.servicios.calculador_barras_columna import CalculadorBarrasColumna
from planos.core.tipos.tipo_entidad import TipoEntidad


class SeparadorColumnas:
    """Separa el marco de columnas de CYPE: un recuadro por columna y, dentro de cada uno, la vista
    XX, los niveles, la vista YY con sus barras y las secciones.

    Se separa por capa y por posición, nunca por cercanía. Lo que no se pueda ubicar se devuelve
    como problema: nada se pierde en silencio."""

    TOL = 0.02
    _SECCION = re.compile(r"Secci[oó]n\s+(\w+)-\w+")
    _NOMBRE = re.compile(r"[A-Z]+\d+\w*")
    _SEPARACION = re.compile(r"c/\d+(?:[.,]\d+)?")
    _NIVEL = re.compile(r"[+-]?\d+(?:[.,]\d+)?")

    def __init__(self, cype: ConfigCype) -> None:
        self._cype = cype
        self._barras = CalculadorBarrasColumna(cype)

    def separar(self, entidades: list[EntidadDibujo]) -> tuple[list[DespieceColumna], list[str]]:
        # El cuadro de materiales es aparte del despiece (a veces se mete en el recuadro de una columna).
        con_caja = [e for e in entidades if e.caja is not None and e.capa not in self._cype.capas_materiales_columna]
        despieces: list[DespieceColumna] = []
        problemas: list[str] = []
        for caja in self._recuadros(con_caja):
            dentro = [e for e in con_caja if caja.contiene_punto(e.caja.centro, self.TOL)]
            despiece, fallas = self._recuadro(caja, dentro)
            problemas += fallas
            if despiece is not None:
                despieces.append(despiece)
        if not despieces and not problemas:
            problemas.append("no se encontró el recuadro de ninguna columna")
        return despieces, problemas

    # ------------------------------------------------------------------ recuadros
    def _recuadros(self, ents: list[EntidadDibujo]) -> list[Caja]:
        """Cada recuadro son dos verticales de la misma altura y las horizontales que las unen."""
        lineas = [e.caja for e in ents if e.capa == self._cype.capa_recuadro_columna and not e.tipo.es_texto]
        verticales = sorted((c for c in lineas if c.ancho < self.TOL < c.alto), key=lambda c: c.xmin)
        cajas: list[Caja] = []
        usadas: set[int] = set()
        for i, izq in enumerate(verticales):
            if i in usadas:
                continue
            for j in range(i + 1, len(verticales)):
                der = verticales[j]
                iguales = abs(der.ymin - izq.ymin) < self.TOL and abs(der.ymax - izq.ymax) < self.TOL
                unidas = any(abs(h.xmin - izq.xmin) < self.TOL and abs(h.xmax - der.xmax) < self.TOL
                             and abs(h.ymin - izq.ymin) < self.TOL for h in lineas if h.alto < self.TOL)
                if j not in usadas and iguales and unidas:
                    cajas.append(Caja(izq.xmin, izq.ymin, der.xmax, izq.ymax))
                    usadas |= {i, j}
                    break
        return sorted(cajas, key=lambda c: (-round(c.ymax, 1), c.xmin))

    def _recuadro(self, caja: Caja, ents: list[EntidadDibujo]) -> tuple[DespieceColumna | None, list[str]]:
        cype = self._cype
        titulos = [e for e in ents if e.capa == cype.capa_titulo_columna and e.tipo.es_texto and self._NOMBRE.match(e.texto_plano.strip())]
        etiqueta = max(titulos, key=lambda e: e.caja.ymax).texto_plano.strip() if titulos else ""
        if not etiqueta:
            return None, ["un recuadro de columna no tiene nombre"]
        cotas_nivel = [e for e in ents if e.capa in cype.capas_cotas_nivel_columna]
        nombres_nivel = [e for e in ents if e.capa == cype.capa_nombres_nivel_columna]
        marcas = [e for e in ents if e.capa == cype.capa_marcas_corte_columna]
        rotulos = [e for e in ents if e.capa == cype.capa_titulos_alzado_columna]
        if not cotas_nivel:
            return None, [f"{etiqueta}: el alzado no trae las cotas de nivel; no se pudo separar"]
        separadas = {e.id for g in (cotas_nivel, nombres_nivel, marcas, rotulos) for e in g}
        separadas |= {e.id for e in ents if e.capa in (cype.capa_recuadro_columna, cype.capa_titulo_columna)}
        resto = [e for e in ents if e.id not in separadas]
        de_seccion = [e for e in resto if e.capa.startswith(cype.prefijos_seccion_columna)]
        x_seccion = min((e.caja.xmin for e in de_seccion), default=caja.xmax) - self.TOL
        x_nivel = Caja.union(e.caja for e in cotas_nivel).centro.x
        vista_xx = [e for e in resto if e.caja.centro.x < x_nivel]
        vista_yy = [e for e in resto if x_nivel <= e.caja.centro.x < x_seccion]
        zona_secciones = [e for e in resto if e.caja.centro.x >= x_seccion]
        cuerpo_xx, cuerpo_yy = self._cuerpo(vista_xx), self._cuerpo(vista_yy)
        if cuerpo_xx is None or cuerpo_yy is None:
            return None, [f"{etiqueta}: no se encontraron las dos vistas del alzado; no se pudo separar"]
        secciones, fallas = self._secciones(etiqueta, zona_secciones, rotulos, marcas, self._barras.tramos(vista_yy, cuerpo_yy.xmax))
        if fallas:
            return None, fallas
        return DespieceColumna(
            etiqueta=etiqueta,
            nombres=tuple(n.strip() for n in etiqueta.split("=")),
            ids_vista=tuple(e.id for e in vista_yy),
            ids_cotas_nivel=tuple(e.id for e in cotas_nivel),
            ids_nombres_nivel=tuple(e.id for e in nombres_nivel),
            secciones=tuple(secciones),
            caja=caja,
            caja_cuerpo=cuerpo_yy,
            caja_vista=Caja.union(e.caja for e in vista_yy + cotas_nivel),
            x_eje_omitido=cuerpo_xx.centro.x,
            y_base=min(e.caja.ymin for e in cotas_nivel if e.tipo is TipoEntidad.LINEA),
            separaciones_alzado=tuple(sorted({m.group(0) for e in vista_yy if e.tipo.es_texto
                                              and (m := self._SEPARACION.search(e.texto_plano))})),
            niveles_distintos=self._niveles_distintos(nombres_nivel, cotas_nivel),
        ), []

    def _cuerpo(self, vista: list[EntidadDibujo]) -> Caja | None:
        cajas = [e.caja for e in vista if e.capa in self._cype.capas_cuerpo_columna]
        return Caja.union(cajas) if cajas else None

    # ------------------------------------------------------------------ secciones
    def _secciones(
        self, etiqueta: str, ents: list[EntidadDibujo], rotulos: list[EntidadDibujo], marcas: list[EntidadDibujo],
        tramos: list[TramoBarra],
    ) -> tuple[list[SeccionColumna], list[str]]:
        """Cada sección tiene su título debajo, y pueden venir en varias columnas de dibujo."""
        titulos = [(m.group(1), e) for e in rotulos if (m := self._SECCION.match(e.texto_plano.strip()))]
        if not titulos:
            return [], [f"{etiqueta}: CYPE no exportó las secciones"]
        bordes = self._columnas_de_dibujo([t for _, t in titulos], ents)
        grupos: dict[str, list[EntidadDibujo]] = {letra: [] for letra, _ in titulos}
        columna_de = {letra: self._columna(bordes, t.caja.centro.x) for letra, t in titulos}
        base_de = {letra: t.caja.ymin for letra, t in titulos}
        techos = self._techos(ents, bordes, columna_de, base_de)
        for e in ents:
            letra = self._duena(e.caja, bordes, columna_de, base_de, techos)
            if letra is None:
                return [], [f"{etiqueta}: '{e.texto_plano or e.capa}' no se pudo asignar a ninguna sección"]
            grupos[letra].append(e)
        vacias = [letra for letra, g in grupos.items() if not g]
        if vacias or len(grupos) != len(titulos):
            return [], [f"{etiqueta}: secciones sin dibujo o repetidas: {', '.join(vacias) or 'letras repetidas'}"]
        secciones = []
        for letra, titulo in titulos:
            propias = grupos[letra]
            corte = self._marca(letra, marcas)
            y_corte = Caja.union(e.caja for e in corte).ymax if corte else titulo.caja.ymin
            firma = self._firma(propias)
            secciones.append(SeccionColumna(
                letra=letra, ids=tuple(e.id for e in propias), ids_titulo=(titulo.id,),
                ids_marca=tuple(e.id for e in corte), caja=Caja.union(e.caja for e in propias),
                y_corte=y_corte, firma=firma, separacion=self._separacion(propias),
                firma_sin_traslapo=self._barras.sin_traslapo(firma, tramos, y_corte) if corte else firma,
            ))
        montadas = [f"{a.letra} y {b.letra}" for i, a in enumerate(secciones) for b in secciones[i + 1:]
                    if a.caja.se_solapa(b.caja, -self.TOL)]
        if montadas:
            return [], [f"{etiqueta}: no se pudieron separar las secciones {'; '.join(montadas)}"]
        return sorted(secciones, key=lambda s: s.y_corte), []

    def _columnas_de_dibujo(self, titulos: list[EntidadDibujo], ents: list[EntidadDibujo]) -> list[float]:
        """Borde izquierdo de cada columna de secciones (lo más a la izquierda del dibujo con ese título)."""
        contornos = sorted((e.caja for e in ents if e.capa in self._cype.capas_contorno_seccion_columna), key=lambda c: c.centro.x)
        bordes: list[float] = []
        fin = None
        for c in contornos:
            if fin is None or c.xmin > fin + 3 * c.ancho:  # otra columna: hay estribos dibujados entre las dos
                bordes.append(min([c.xmin] + [e.caja.xmin for e in ents if e.capa.startswith(self._cype.prefijos_seccion_columna)
                                              and c.xmin - 2 * c.ancho < e.caja.xmin <= c.xmin]))
                fin = c.xmax
            else:
                fin = max(fin, c.xmax)
        return bordes or [min(t.caja.xmin for t in titulos)]

    def _debajo(self, col: int, y: float, columna_de: dict[str, int], base_de: dict[str, float]) -> str | None:
        """El título más alto que queda por debajo de esa altura, en esa columna de dibujo."""
        letras = [k for k, c in columna_de.items() if c == col and base_de[k] <= y + self.TOL]
        return max(letras, key=lambda k: base_de[k], default=None)

    def _techos(
        self, ents: list[EntidadDibujo], bordes: list[float], columna_de: dict[str, int], base_de: dict[str, float]
    ) -> dict[str, float]:
        """Hasta dónde sube cada sección: su contorno de concreto más el espacio de las etiquetas."""
        techos: dict[str, float] = {}
        for e in ents:
            if e.capa not in self._cype.capas_contorno_seccion_columna:
                continue
            letra = self._debajo(self._columna(bordes, e.caja.centro.x), e.caja.centro.y, columna_de, base_de)
            if letra is not None:
                techos[letra] = max(techos.get(letra, e.caja.ymax), e.caja.ymax + e.caja.alto)
        return techos

    def _duena(
        self, caja: Caja, bordes: list[float], columna_de: dict[str, int], base_de: dict[str, float], techos: dict[str, float]
    ) -> str | None:
        """La sección a la que pertenece un trazo. Los estribos de una columna de dibujo pueden
        pasar el borde de la siguiente: se prueba de derecha a izquierda hasta la que lo cubre."""
        candidatas = [self._debajo(col, caja.centro.y, columna_de, base_de)
                      for col in range(self._columna(bordes, caja.centro.x), -1, -1)]
        halladas = [k for k in candidatas if k is not None]
        cubren = [k for k in halladas if caja.centro.y <= techos.get(k, base_de[k])]
        return next(iter(cubren or halladas), None)

    def _columna(self, bordes: list[float], x: float) -> int:
        return max((i for i, b in enumerate(bordes) if x >= b - self.TOL), default=0)

    @staticmethod
    def _marca(letra: str, marcas: list[EntidadDibujo]) -> list[EntidadDibujo]:
        """Las flechas de un corte quedan a la altura de su letra, a cada lado del alzado."""
        alturas = [e.caja.centro.y for e in marcas if e.tipo.es_texto and e.texto_plano.strip() == letra]
        if not alturas:
            return []
        y = sum(alturas) / len(alturas)
        otras = [e.caja.centro.y for e in marcas if e.tipo.es_texto and e.texto_plano.strip() != letra]
        return [e for e in marcas if (not e.tipo.es_texto or e.texto_plano.strip() == letra)
                and all(abs(e.caja.centro.y - y) <= abs(e.caja.centro.y - o) for o in otras)]

    def _firma(self, ents: list[EntidadDibujo]) -> tuple[str, ...]:
        """Barras totales, estribos (sin separación), perfil metálico y medidas acotadas del concreto."""
        cype = self._cype
        partes = [e.texto_plano.strip() for e in ents if e.tipo.es_texto
                  and e.capa == cype.capa_barras_seccion_columna and e.texto_plano.strip()[:1].isdigit()]
        partes += [self._SEPARACION.sub("", e.texto_plano.strip()) for e in ents
                   if e.tipo.es_texto and e.capa == cype.capa_estribos_seccion_columna]
        partes += [e.texto_plano.strip() for e in ents if e.tipo.es_texto and e.capa == cype.capa_perfil_seccion_columna]
        cotas = sorted((e.texto or "").strip() for e in ents if e.tipo is TipoEntidad.COTA)
        partes += [f"{lado} {valor}" for lado, valor in zip("ab", cotas)]
        return tuple(sorted(set(partes)))

    def _separacion(self, ents: list[EntidadDibujo]) -> str:
        textos = [e.texto_plano for e in ents if e.tipo.es_texto and e.capa == self._cype.capa_estribos_seccion_columna]
        halladas = [m.group(0) for t in textos if (m := self._SEPARACION.search(t))]
        return halladas[0] if halladas else ""

    # ------------------------------------------------------------------ niveles
    def _niveles_distintos(self, nombres: list[EntidadDibujo], cotas: list[EntidadDibujo]) -> tuple[str, ...]:
        """Compara 'N+5.90' con la cota escrita a esa altura. Si no coinciden, el plano lo tiene que mostrar."""
        lineas = [e.caja.centro.y for e in cotas if e.tipo is TipoEntidad.LINEA]
        distintos = []
        for n in nombres:
            if not n.tipo.es_texto or not lineas or not (valor := self._NIVEL.search(n.texto_plano)):
                continue
            y = min(lineas, key=lambda v: abs(v - n.caja.centro.y))
            textos = [e for e in cotas if e.tipo.es_texto and e.caja.centro.y > y]
            cota = min(textos, key=lambda e: e.caja.centro.y - y, default=None)
            if cota is not None and (c := self._NIVEL.search(cota.texto_plano)) and abs(self._numero(c) - self._numero(valor)) > 0.005:
                distintos.append(f"{n.texto_plano.strip()} está acotado como {cota.texto_plano.strip()}")
        return tuple(distintos)

    @staticmethod
    def _numero(m: re.Match) -> float:
        return float(m.group(0).replace(",", "."))
