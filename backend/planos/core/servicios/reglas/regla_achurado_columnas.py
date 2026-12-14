from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaAchuradoColumnas(IReglaVerificable):
    """PLA-02: cada columna de cada planta está rellena con SOLID en ACHURADO FUERTE."""

    id = "PLA-02"
    CAPA = "ACHURADO FUERTE"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        capa_col = ctx.configuracion.cype.capa_columna
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            ents = ctx.salida.entidades(ids=b.ids)
            solidos = [e.caja for e in ents if e.tipo is TipoEntidad.ACHURADO and e.capa == self.CAPA
                       and (e.texto or "").upper().startswith("SOLID") and e.caja]
            columnas = [e for e in ents if e.capa == capa_col and e.tipo in (TipoEntidad.POLILINEA, TipoEntidad.CIRCULO) and e.caja]
            revisados += len(columnas)
            sin = [c for c in columnas if not any(GeometriaBasica.iguales(s, c.caja, 0.01) for s in solidos)]
            if sin:
                fallas.append(f"{b.etiqueta}: {len(sin)} columnas sin relleno SOLID en {self.CAPA}")
        return ResultadoRegla.de(fallas, revisados)
