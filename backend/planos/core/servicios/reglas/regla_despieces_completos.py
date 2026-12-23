from __future__ import annotations

import re

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaDespiecesCompletos(IReglaVerificable):
    """COM-01: si CYPE exportó despieces de zapatas, todos están en el plano (se leen los marcos de
    los DWG, no lo que el agente dice que encontró)."""

    id = "COM-01"
    NOMBRE = re.compile(r"C\d+")

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        capa = ctx.configuracion.cype.capa_referencia_cimentacion
        exportados: set[str] = set()
        for f in ctx.fuentes:
            doc = ctx.documentos_fuente.get(f.nombre)
            for m in f.marcos if doc else ():
                for e in doc.entidades(ids=m.ids, capas=[capa]):
                    if e.tipo.es_texto:
                        exportados |= set(self.NOMBRE.findall(e.texto_plano))
        en_plano = {n for b in ctx.bloques_de(TipoBloque.DESPIECE_ZAPATA) if b.ids for n in self.NOMBRE.findall(b.etiqueta)}
        faltan = sorted(exportados - en_plano, key=lambda n: int(n[1:]))
        return ResultadoRegla.de([f"Despieces de zapata exportados por CYPE que no están: {', '.join(faltan)}"] if faltan else [], len(exportados))
