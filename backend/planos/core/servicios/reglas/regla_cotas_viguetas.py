from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.servicios.reglas.vista_planta import VistaPlanta
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaCotasViguetas(IReglaVerificable):
    """VGT-06: cada paño con viguetas tiene su fila de cotas con el estilo de viguetas."""

    id = "VGT-06"

    def __init__(self, geometria: IGeometriaPaneles) -> None:
        self._geo = geometria

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        estilo = ctx.configuracion.cota_viguetas
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            v = VistaPlanta(ctx, b, self._geo)
            if v.placa is None:
                continue
            lineas = v.lineas(VistaPlanta.CAPA_VIGUETAS)
            cotas = [e for e in v.entidades if e.tipo is TipoEntidad.COTA and e.estilo == estilo and len(e.puntos) >= 3]
            sin = []
            for n, pano in enumerate(v.panos, start=1):
                if n in v.placa.vacios or not any(GeometriaBasica.dentro(VistaPlanta.medio(l), pano) for l in lineas):
                    continue
                revisados += 1
                if not any(GeometriaBasica.dentro(c.puntos[1], pano) or GeometriaBasica.dentro(c.puntos[2], pano) for c in cotas):
                    sin.append(n)
            if sin:
                fallas.append(f"{b.etiqueta}: paños {sin} sin fila de cotas de viguetas")
        return ResultadoRegla.de(fallas, revisados)
