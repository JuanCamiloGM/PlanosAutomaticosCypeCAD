from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.vista_planta import VistaPlanta
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaNombreVigueta(IReglaVerificable):
    """VGT-05: cada nombre de vigueta queda entre las dos líneas de una vigueta y a lo largo de
    ella (no sobre vigas ni en el aire)."""

    id = "VGT-05"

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
            malos = 0
            for t in v.textos(VistaPlanta.CAPA_NOMBRES_VIGUETA):
                revisados += 1
                if not any(self._dentro(t.puntos[0], l, p.ancho_vigueta, vertical) for l in lineas):
                    malos += 1
            if malos:
                fallas.append(f"{b.etiqueta}: {malos} nombres de vigueta fuera de su vigueta")
        return ResultadoRegla.de(fallas, revisados)

    @staticmethod
    def _dentro(q, linea, ancho: float, vertical: bool) -> bool:
        """El punto está a menos de medio ancho de la línea y entre sus extremos."""
        a, b = linea.puntos[0], linea.puntos[-1]
        if vertical:
            return abs(a.x - q.x) <= ancho / 2 + 0.002 and min(a.y, b.y) - 1e-6 <= q.y <= max(a.y, b.y) + 1e-6
        return abs(a.y - q.y) <= ancho / 2 + 0.002 and min(a.x, b.x) - 1e-6 <= q.x <= max(a.x, b.x) + 1e-6
