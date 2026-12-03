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
from planos.core.servicios.extractor_segmentos import ExtractorSegmentos
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class AgentePlacaAligerada(AgenteBase):
    """Dibuja las viguetas de la placa aligerada en cada paño (entre vigas) con el ancho, la
    separación entre ejes y la orientación que confirmó el usuario, y las acota con el estilo
    pequeño de viguetas, dentro del paño (nunca encima de vigas ni columnas)."""

    nombre = "placa_aligerada"
    descripcion = "Dibuja y acota las viguetas de la placa aligerada"
    requiere = ('plantas',)

    ALTURA_ROTULO = 0.06
    FRACCIONES_COTA = (0.25, 0.5, 0.75, 0.15, 0.85)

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
        escaleras = [e.caja for e in ents if e.capa.startswith("ESC_") and e.caja]
        excluir = [Caja.union(escaleras)] if escaleras else []
        panos = self._geo.panos(caras, columnas, excluir, max(0.6, p.separacion_ejes))
        total, sin_cota = 0, 0
        for pano in panos:
            n = self._viguetas_pano(ctx, planta, pano, p)
            total += n
            if n and not self._acotar(ctx, planta, pano, p):
                sin_cota += 1
        res.metricas[f"viguetas {planta.etiqueta}"] = total
        res.agregar(
            Severidad.INFO,
            f"{planta.etiqueta}: {total} viguetas en {len(panos)} paños "
            f"(ancho {p.ancho_vigueta:.2f} m, ejes cada {p.separacion_ejes:.2f} m, {p.orientacion.value})",
        )
        if escaleras:
            res.agregar(Severidad.INFO, f"{planta.etiqueta}: el paño de la escalera se dejó sin viguetas")
        if sin_cota:
            res.agregar(Severidad.AVISO, f"{planta.etiqueta}: {sin_cota} paños sin lugar libre para la cota de viguetas")

    def _posiciones(self, lo: float, hi: float, p: ParametrosPlaca) -> list[tuple[float, float]]:
        ancho = hi - lo
        n = math.floor(ancho / p.separacion_ejes + 1e-9)
        if n < 1:
            return []
        libre = p.separacion_libre
        borde = (ancho + libre - n * p.separacion_ejes) / 2
        return [(lo + borde + k * p.separacion_ejes, lo + borde + k * p.separacion_ejes + p.ancho_vigueta) for k in range(n)]

    def _viguetas_pano(self, ctx, planta: Bloque, pano: list[Punto], p: ParametrosPlaca) -> int:
        lo, hi = self._geo.extension(pano, p.orientacion)
        caja = Caja.de_puntos(pano)
        vertical = p.orientacion is Orientacion.VERTICAL
        n = 0
        for izq, der in self._posiciones(lo, hi, p):
            for borde in (izq, der):
                a, b = (Punto(borde, caja.ymin - 1), Punto(borde, caja.ymax + 1)) if vertical else (
                    Punto(caja.xmin - 1, borde), Punto(caja.xmax + 1, borde))
                for t0, t1 in self._geo.recortar(pano, a, b):
                    planta.ids.append(ctx.salida.agregar_linea(t0, t1, "VIGUETAS", self.nombre))
            centro = (izq + der) / 2
            a, b = (Punto(centro, caja.ymin - 1), Punto(centro, caja.ymax + 1)) if vertical else (
                Punto(caja.xmin - 1, centro), Punto(caja.xmax + 1, centro))
            tramos = self._geo.recortar(pano, a, b)
            if tramos:
                t0, t1 = max(tramos, key=lambda t: t[0].distancia(t[1]))
                medio = Punto((t0.x + t1.x) / 2, (t0.y + t1.y) / 2)
                planta.ids.append(ctx.salida.agregar_texto(
                    f"VT ({p.ancho_vigueta:.2f}X{p.altura_placa:.2f})", medio, self.ALTURA_ROTULO, "50-10",
                    "VIGUETAS-TEXTO", self.nombre, AlineacionTexto.CENTRO_MEDIO, 90.0 if vertical else 0.0,
                ))
            n += 1
        return n

    def _acotar(self, ctx, planta: Bloque, pano: list[Punto], p: ParametrosPlaca) -> bool:
        cfg = ctx.configuracion
        lo, hi = self._geo.extension(pano, p.orientacion)
        posiciones = self._posiciones(lo, hi, p)
        puntos = [lo] + [v for par in posiciones for v in par] + [hi]
        caja = Caja.de_puntos(pano)
        vertical = p.orientacion is Orientacion.VERTICAL
        for f in self.FRACCIONES_COTA:
            # Línea de cota perpendicular a las viguetas; debe quedar completa dentro del paño.
            if vertical:
                y = caja.ymin + f * caja.alto
                tramos = self._geo.recortar(pano, Punto(lo - 0.01, y), Punto(hi + 0.01, y))
                largo = sum(t0.distancia(t1) for t0, t1 in tramos)
            else:
                x = caja.xmin + f * caja.ancho
                tramos = self._geo.recortar(pano, Punto(x, lo - 0.01), Punto(x, hi + 0.01))
                largo = sum(t0.distancia(t1) for t0, t1 in tramos)
            if len(tramos) != 1 or largo < (hi - lo) - 0.005:
                continue
            for a, b in zip(puntos, puntos[1:]):
                if b - a < 1e-6:
                    continue
                if vertical:
                    p1, p2, ub, ang = Punto(a, y), Punto(b, y), Punto(a, y), 0
                else:
                    p1, p2, ub, ang = Punto(x, a), Punto(x, b), Punto(x, a), 90
                planta.ids.append(ctx.salida.agregar_cota_lineal(p1, p2, ub, ang, cfg.cota_viguetas, cfg.capa_cotas, self.nombre))
            return True
        return False
