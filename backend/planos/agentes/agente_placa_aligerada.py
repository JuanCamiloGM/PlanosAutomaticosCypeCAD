from __future__ import annotations

import math

from planos.agentes.agente_base import AgenteBase
from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.parametros_placa import ParametrosPlaca
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.calculador_riostras import CalculadorRiostras
from planos.core.servicios.extractor_segmentos import ExtractorSegmentos
from planos.core.servicios.ordenador_panos import OrdenadorPanos
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class AgentePlacaAligerada(AgenteBase):
    """Dibuja las viguetas de la placa aligerada en cada paño (entre vigas) con el ancho, la
    separación entre ejes y la orientación que confirmó el usuario, y las acota con el estilo
    pequeño de viguetas, dentro del paño (nunca encima de vigas ni columnas).

    Cada vigueta va de cara a cara de viga, centrada en el paño. Las riostras cruzan el paño de
    cara a cara de viga, con separación máxima de 10 veces el espesor de la placa o 4 m. Los paños que el usuario marcó
    como vacíos (escalera, huecos) quedan sin viguetas. El nombre de la vigueta va dentro de
    ella, en cada tramo."""

    nombre = "placa_aligerada"
    descripcion = "Dibuja y acota las viguetas de la placa aligerada"
    requiere = ('plantas',)

    ESTILO_ROTULO = "50 - 10 VIGUETAS"
    ALTURA_ROTULO = 0.06
    DISTANCIA_COTA = 0.6  # la fila de cotas va a esta distancia de la cara de la viga (como en las entregas)
    FRACCIONES_COTA = (0.25, 0.75, 0.5, 0.15, 0.85)
    MEDIDA_ANGOSTA = 0.2  # bajo esta medida el texto no cabe entre las líneas de cota
    DESPLAZAMIENTO_TEXTO = 0.1

    def __init__(self, geometria: IGeometriaPaneles) -> None:
        self._geo = geometria

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        plantas = ctx.bloques_de(TipoBloque.PLANTA_PISO)
        if not plantas:
            res.agregar(Severidad.AVISO, "No hay plantas para la placa aligerada")
            return False
        cfg = ctx.configuracion
        self._preparar_capas(ctx, "VIGUETAS", "VIGUETAS-TEXTO", cfg.capa_cotas)
        estilo = cfg.estilos_cota[cfg.cota_viguetas]
        ctx.salida.asegurar_estilo_texto(cfg.estilos_texto[estilo.estilo_texto])
        ctx.salida.asegurar_estilo_texto(cfg.estilos_texto[self.ESTILO_ROTULO])
        ctx.salida.asegurar_estilo_cota(estilo)
        hizo = False
        for planta in plantas:
            params = ctx.placas.get(planta.etiqueta)
            if params is None:
                res.agregar(Severidad.INFO, f"{planta.etiqueta}: sin datos de placa aligerada; no se dibujan viguetas")
                continue
            errores = params.validar()
            if errores:
                res.agregar(Severidad.ERROR, f"{planta.etiqueta}: datos de placa inválidos", "; ".join(errores))
                continue
            hizo = True
            self._planta(ctx, res, planta, params)
            planta.caja = ctx.salida.caja_de(planta.ids)
        return hizo or None

    def _planta(self, ctx: ContextoEjecucion, res: ResultadoAgente, planta: Bloque, p: ParametrosPlaca) -> None:
        cype = ctx.configuracion.cype
        ents = ctx.salida.entidades(ids=planta.ids)
        caras = ExtractorSegmentos().extraer([e for e in ents if e.capa == "VIG_CARAS"])
        columnas = [
            e.caja for e in ents
            if e.capa == cype.capa_columna and e.tipo in (TipoEntidad.POLILINEA, TipoEntidad.CIRCULO) and e.caja
        ]
        panos = OrdenadorPanos().ordenar(
            self._geo.panos(caras, columnas, [], max(0.6, p.separacion_ejes)), planta.transformacion.inversa().aplicar
        )
        fuera = [n for n in p.vacios if n > len(panos)]
        if fuera:
            res.agregar(Severidad.AVISO, f"{planta.etiqueta}: los paños vacíos {fuera} no existen (hay {len(panos)})")
        textos = [e.caja for e in ents if e.tipo.es_texto and e.caja]
        total, sin_cota, n_riostras = 0, 0, 0
        for numero, pano in enumerate(panos, start=1):
            if numero in p.vacios:
                continue
            n, riostras = self._viguetas_pano(ctx, planta, pano, p)
            total += n
            n_riostras += len(riostras)
            if n and not self._acotar(ctx, planta, pano, p, textos + riostras):
                sin_cota += 1
        res.metricas[f"viguetas {planta.etiqueta}"] = total
        res.agregar(
            Severidad.INFO,
            f"{planta.etiqueta}: {total} viguetas en {len(panos) - len(set(p.vacios) & set(range(1, len(panos) + 1)))} paños "
            f"(ancho {p.ancho_vigueta:.2f} m, ejes cada {p.separacion_ejes:.2f} m, {p.orientacion.value}); "
            f"{n_riostras} riostras (separación máx. {self._smax(ctx, p):.2f} m)",
        )
        if p.vacios:
            res.agregar(Severidad.INFO, f"{planta.etiqueta}: paños sin placa (vacíos) {sorted(p.vacios)}")
        if sin_cota:
            res.agregar(Severidad.AVISO, f"{planta.etiqueta}: {sin_cota} paños sin lugar libre para la cota de viguetas")

    @staticmethod
    def _smax(ctx: ContextoEjecucion, p: ParametrosPlaca) -> float:
        cfg = ctx.configuracion.placa
        return CalculadorRiostras(cfg.factor_espesor, cfg.separacion_maxima).separacion_maxima(p.altura_placa)

    def _posiciones(self, lo: float, hi: float, p: ParametrosPlaca) -> list[tuple[float, float]]:
        ancho = hi - lo
        n = math.floor(ancho / p.separacion_ejes + 1e-9)
        if n < 1:
            return []
        libre = p.separacion_libre
        borde = (ancho + libre - n * p.separacion_ejes) / 2
        return [(lo + borde + k * p.separacion_ejes, lo + borde + k * p.separacion_ejes + p.ancho_vigueta) for k in range(n)]

    def _viguetas_pano(self, ctx, planta: Bloque, pano: list[Punto], p: ParametrosPlaca) -> tuple[int, list[Caja]]:
        """Dibuja viguetas y riostras del paño. Devuelve cuántas viguetas y las franjas de las
        riostras (para que la fila de cotas no caiga encima)."""
        lo, hi = self._geo.extension(pano, p.orientacion)
        caja = Caja.de_puntos(pano)
        vertical = p.orientacion is Orientacion.VERTICAL
        posiciones = self._posiciones(lo, hi, p)
        if not posiciones:
            return 0, []
        # Riostras: transversales a las viguetas, a lo largo de la luz (de cara a cara de viga).
        luz_desde, luz_hasta = (caja.ymin, caja.ymax) if vertical else (caja.xmin, caja.xmax)
        cfg = ctx.configuracion.placa
        riostras = CalculadorRiostras(cfg.factor_espesor, cfg.separacion_maxima).posiciones(
            luz_desde, luz_hasta, p.altura_placa, p.ancho_vigueta
        )
        franjas = []
        for r0, r1 in riostras:
            for borde in (r0, r1):
                a, b = (Punto(caja.xmin - 1, borde), Punto(caja.xmax + 1, borde)) if vertical else (
                    Punto(borde, caja.ymin - 1), Punto(borde, caja.ymax + 1))
                for t0, t1 in self._geo.recortar(pano, a, b):
                    planta.ids.append(ctx.salida.agregar_linea(t0, t1, "VIGUETAS", self.nombre))
            franjas.append(Caja(caja.xmin, r0, caja.xmax, r1) if vertical else Caja(r0, caja.ymin, r1, caja.ymax))
        texto = f"VT ({p.ancho_vigueta:.2f}X{p.altura_placa:.2f})"
        largo_texto = 0.6 * self.ALTURA_ROTULO * len(texto)
        for izq, der in posiciones:
            for borde in (izq, der):
                a, b = (Punto(borde, caja.ymin - 1), Punto(borde, caja.ymax + 1)) if vertical else (
                    Punto(caja.xmin - 1, borde), Punto(caja.xmax + 1, borde))
                for t0, t1 in self._geo.recortar(pano, a, b):
                    planta.ids.append(ctx.salida.agregar_linea(t0, t1, "VIGUETAS", self.nombre))
            centro = (izq + der) / 2
            a, b = (Punto(centro, caja.ymin - 1), Punto(centro, caja.ymax + 1)) if vertical else (
                Punto(caja.xmin - 1, centro), Punto(caja.xmax + 1, centro))
            # El nombre va dentro de la vigueta, en cada tramo entre vigas y riostras.
            for t0, t1 in self._geo.recortar(pano, a, b):
                for u0, u1 in self._tramos_entre_riostras(t0, t1, riostras, vertical):
                    if u0.distancia(u1) < 1.3 * largo_texto:
                        continue  # tramo corto: el nombre no cabe dentro de la vigueta
                    medio = Punto((u0.x + u1.x) / 2, (u0.y + u1.y) / 2)
                    planta.ids.append(ctx.salida.agregar_texto(
                        texto, medio, self.ALTURA_ROTULO, self.ESTILO_ROTULO,
                        "VIGUETAS-TEXTO", self.nombre, AlineacionTexto.CENTRO_MEDIO, 90.0 if vertical else 0.0,
                    ))
        return len(posiciones), franjas

    @staticmethod
    def _tramos_entre_riostras(t0: Punto, t1: Punto, riostras, vertical: bool) -> list[tuple[Punto, Punto]]:
        coord = (lambda q: q.y) if vertical else (lambda q: q.x)
        a, b = sorted((t0, t1), key=coord)
        cortes = [coord(a)] + [v for r in riostras if coord(a) < r[0] and r[1] < coord(b) for v in r] + [coord(b)]
        punto = (lambda v: Punto(a.x, v)) if vertical else (lambda v: Punto(v, a.y))
        return [(punto(cortes[k]), punto(cortes[k + 1])) for k in range(0, len(cortes) - 1, 2)]

    def _acotar(self, ctx, planta: Bloque, pano: list[Punto], p: ParametrosPlaca, textos: list[Caja]) -> bool:
        cfg = ctx.configuracion
        lo, hi = self._geo.extension(pano, p.orientacion)
        posiciones = self._posiciones(lo, hi, p)
        internos = [v for par in posiciones for v in par]
        caja = Caja.de_puntos(pano)
        vertical = p.orientacion is Orientacion.VERTICAL
        if vertical:
            candidatas = [caja.ymin + self.DISTANCIA_COTA, caja.ymax - self.DISTANCIA_COTA]
            candidatas += [caja.ymin + f * caja.alto for f in self.FRACCIONES_COTA]
        else:
            candidatas = [caja.xmin + self.DISTANCIA_COTA, caja.xmax - self.DISTANCIA_COTA]
            candidatas += [caja.xmin + f * caja.ancho for f in self.FRACCIONES_COTA]
        for c in candidatas:
            # Línea de cota perpendicular a las viguetas; debe quedar completa dentro del paño.
            if vertical:
                y = c
                tramos = self._geo.recortar(pano, Punto(lo - 0.01, y), Punto(hi + 0.01, y))
            else:
                x = c
                tramos = self._geo.recortar(pano, Punto(x, lo - 0.01), Punto(x, hi + 0.01))
            if len(tramos) != 1 or not internos:
                continue
            # La cadena va de cara a cara de viga a esta altura (los paños pueden no ser rectos).
            t0, t1 = tramos[0]
            ini, fin = sorted((t0.x, t1.x) if vertical else (t0.y, t1.y))
            if ini > internos[0] + 1e-6 or fin < internos[-1] - 1e-6:
                continue
            franja = (
                Caja(ini, y - 2 * self.DESPLAZAMIENTO_TEXTO, fin, y + self.DESPLAZAMIENTO_TEXTO) if vertical
                else Caja(x - 2 * self.DESPLAZAMIENTO_TEXTO, ini, x + self.DESPLAZAMIENTO_TEXTO, fin)
            )
            if any(franja.se_solapa(t) for t in textos):
                continue  # la fila de cotas no se monta sobre textos de CYPE
            puntos = [ini] + internos + [fin]
            for a, b in zip(puntos, puntos[1:]):
                if b - a < 1e-6:
                    continue
                # Medidas angostas (la vigueta de 0.10): el texto sale abajo con línea guía.
                fuera = (b - a) < self.MEDIDA_ANGOSTA
                medio = (a + b) / 2
                if vertical:
                    p1, p2, ub, ang = Punto(a, y), Punto(b, y), Punto(a, y), 0
                    texto = Punto(medio + self.DESPLAZAMIENTO_TEXTO, y - self.DESPLAZAMIENTO_TEXTO) if fuera else None
                else:
                    p1, p2, ub, ang = Punto(x, a), Punto(x, b), Punto(x, a), 90
                    texto = Punto(x - self.DESPLAZAMIENTO_TEXTO, medio + self.DESPLAZAMIENTO_TEXTO) if fuera else None
                planta.ids.append(ctx.salida.agregar_cota_lineal(
                    p1, p2, ub, ang, cfg.cota_viguetas, cfg.capa_cotas, self.nombre, texto_en=texto
                ))
            return True
        return False
