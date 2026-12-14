from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.servicios.reglas.vista_planta import VistaPlanta
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaPanosVacios(IReglaVerificable):
    """VGT-02: los paños que el usuario marcó como vacíos no tienen viguetas, riostras ni nombres."""

    id = "VGT-02"

    def __init__(self, geometria: IGeometriaPaneles) -> None:
        self._geo = geometria

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            v = VistaPlanta(ctx, b, self._geo)
            if v.placa is None or not v.placa.vacios:
                continue
            panos = v.panos
            elementos = v.lineas(VistaPlanta.CAPA_VIGUETAS) + v.textos(VistaPlanta.CAPA_NOMBRES_VIGUETA)
            for n in v.placa.vacios:
                revisados += 1
                if n > len(panos):
                    fallas.append(f"{b.etiqueta}: el paño vacío {n} no existe (hay {len(panos)})")
                    continue
                dentro = [e for e in elementos if GeometriaBasica.dentro(VistaPlanta.medio(e), panos[n - 1])]
                if dentro:
                    fallas.append(f"{b.etiqueta}: el paño vacío {n} tiene {len(dentro)} elementos de placa")
        return ResultadoRegla.de(fallas, revisados)
