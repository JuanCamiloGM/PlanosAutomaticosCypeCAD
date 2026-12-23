from __future__ import annotations

import re

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaColumnasConDespiece(IReglaVerificable):
    """COL-01: cada columna de la planta de cimentación tiene su despiece en el plano, una sola vez."""

    id = "COL-01"
    NOMBRE = re.compile(r"[A-Z]+\d+")

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        ids = [i for b in ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION) for i in b.ids]
        capa = ctx.configuracion.cype.capa_nombre_columna
        en_planta = {t for e in ctx.salida.entidades(ids=ids, capas=[capa]) if e.tipo.es_texto
                     and self.NOMBRE.fullmatch(t := e.texto_plano.strip())}
        en_despiece = [n for b in ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA) if b.ids for n in b.etiqueta.split("=")]
        faltan = sorted(en_planta - set(en_despiece), key=lambda n: (len(n), n))
        repetidas = sorted({n for n in en_despiece if en_despiece.count(n) > 1})
        fallas = [f"Columnas sin despiece: {', '.join(faltan)}"] if faltan else []
        if repetidas:
            fallas.append(f"Columnas con más de un despiece: {', '.join(repetidas)}")
        return ResultadoRegla.de(fallas, len(en_planta))
