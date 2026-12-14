from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.calculador_riostras import CalculadorRiostras
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.servicios.reglas.vista_planta import VistaPlanta
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaRiostras(IReglaVerificable):
    """VGT-04: en cada paño con viguetas, ningún tramo libre de la luz (entre vigas y riostras)
    pasa la separación máxima: menor entre 10 veces el espesor de la placa y 4 m."""

    id = "VGT-04"

    def __init__(self, geometria: IGeometriaPaneles) -> None:
        self._geo = geometria

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        cfg = ctx.configuracion.placa
        regla = CalculadorRiostras(cfg.factor_espesor, cfg.separacion_maxima)
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            v = VistaPlanta(ctx, b, self._geo)
            p = v.placa
            if p is None:
                continue
            smax = regla.separacion_maxima(p.altura_placa)
            vertical = p.orientacion is Orientacion.VERTICAL
            lineas = v.lineas(VistaPlanta.CAPA_VIGUETAS)
            for n, pano in enumerate(v.panos, start=1):
                if n in p.vacios:
                    continue
                propias = [l for l in lineas if GeometriaBasica.dentro(VistaPlanta.medio(l), pano)]
                if not any(VistaPlanta.es_vertical(l) == vertical for l in propias):
                    continue  # paño sin viguetas
                revisados += 1
                caja = Caja.de_puntos(pano)
                desde, hasta = (caja.ymin, caja.ymax) if vertical else (caja.xmin, caja.xmax)
                cortes = sorted(l.puntos[0].y if vertical else l.puntos[0].x
                                for l in propias if VistaPlanta.es_vertical(l) != vertical)
                bordes = [desde] + cortes + [hasta]
                libres = [bordes[k + 1] - bordes[k] for k in range(0, len(bordes) - 1, 2)]
                if max(libres) > smax + 0.005:
                    fallas.append(f"{b.etiqueta} paño {n}: tramo libre de {max(libres):.2f} m (máximo {smax:.2f} m)")
        return ResultadoRegla.de(fallas, revisados)
