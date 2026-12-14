from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.servicios.reglas.vista_planta import VistaPlanta
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaSeparacionViguetas(IReglaVerificable):
    """VGT-03: en cada paño las viguetas tienen el ancho y la separación entre ejes de la
    solicitud, y quedan centradas (mismo espacio libre a ambos lados)."""

    id = "VGT-03"
    TOL = 0.003
    TOL_CENTRADO = 0.03

    def __init__(self, geometria: IGeometriaPaneles) -> None:
        self._geo = geometria

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            v = VistaPlanta(ctx, b, self._geo)
            p = v.placa
            if p is None:
                continue
            vertical = p.orientacion is Orientacion.VERTICAL
            lineas = [l for l in v.lineas(VistaPlanta.CAPA_VIGUETAS) if VistaPlanta.es_vertical(l) == vertical]
            for n, pano in enumerate(v.panos, start=1):
                if n in p.vacios:
                    continue
                propias = [l for l in lineas if GeometriaBasica.dentro(VistaPlanta.medio(l), pano)]
                if not propias:
                    continue
                revisados += 1
                pos = sorted({round(l.puntos[0].x if vertical else l.puntos[0].y, 4) for l in propias})
                problema = self._problema(pos, self._geo.extension(pano, p.orientacion), p.ancho_vigueta, p.separacion_ejes)
                if problema:
                    fallas.append(f"{b.etiqueta} paño {n}: {problema}")
        return ResultadoRegla.de(fallas, revisados)

    def _problema(self, pos: list[float], extension: tuple[float, float], ancho: float, sep: float) -> str:
        if len(pos) % 2:
            return f"{len(pos)} líneas: alguna vigueta no tiene sus dos líneas"
        pares = list(zip(pos[0::2], pos[1::2]))
        if any(abs((b - a) - ancho) > self.TOL for a, b in pares):
            return f"ancho de vigueta distinto de {ancho:.2f}"
        ejes = [(a + b) / 2 for a, b in pares]
        if any(abs((y - x) - sep) > self.TOL for x, y in zip(ejes, ejes[1:])):
            return f"separación entre ejes distinta de {sep:.2f}"
        lo, hi = extension
        izq, der = pares[0][0] - lo, hi - pares[-1][1]
        if abs(izq - der) > self.TOL_CENTRADO:
            return f"no está centrada: {izq:.2f} a un lado y {der:.2f} al otro"
        return ""
