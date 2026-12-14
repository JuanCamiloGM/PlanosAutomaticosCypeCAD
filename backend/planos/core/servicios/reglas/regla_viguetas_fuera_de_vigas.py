from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.servicios.reglas.vista_planta import VistaPlanta
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaViguetasFueraDeVigas(IReglaVerificable):
    """VGT-01: ninguna línea de vigueta o riostra cruza la cara de una viga ni entra en una
    columna (medido contra las caras de CYPE, sin usar los paños que calculó el agente)."""

    id = "VGT-01"

    def __init__(self, geometria: IGeometriaPaneles) -> None:
        self._geo = geometria

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            v = VistaPlanta(ctx, b, self._geo)
            lineas = v.lineas(VistaPlanta.CAPA_VIGUETAS)
            revisados += len(lineas)
            malas = 0
            for l in lineas:
                a, c = l.puntos[0], l.puntos[-1]
                cruza = any(GeometriaBasica.cruza(a, c, s.a, s.b) for s in v.caras)
                medio = VistaPlanta.medio(l)
                en_columna = any(col.caja.contiene_punto(medio, -0.005) for col in v.columnas)
                if cruza or en_columna:
                    malas += 1
            if malas:
                fallas.append(f"{b.etiqueta}: {malas} líneas de vigueta o riostra cruzan una viga o entran en una columna")
        return ResultadoRegla.de(fallas, revisados)
