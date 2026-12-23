from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.ordenador_nombres import OrdenadorNombres
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.servicios.separador_escaleras import SeparadorEscaleras
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_marco import TipoMarco


class AgenteDespieceEscaleras(AgenteBase):
    """Despiece de escaleras: el detalle completo de CYPE, sin su recuadro ni la tabla de acero."""

    nombre = "despiece_escaleras"
    descripcion = "Lleva al plano el despiece de cada escalera"
    requiere = ("inventario",)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        marcos, avisos = SelectorFuentes().elegir(ctx.fuentes, TipoMarco.ESCALERA)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        if not marcos:
            res.agregar(Severidad.AVISO, "Los DWG de CYPE no traen el despiece de escaleras: si el proyecto tiene escalera de concreto, expórtelo")
            return False
        separador = SeparadorEscaleras(ctx.configuracion.cype)
        total = 0
        for marco in marcos:
            fuente = ctx.documentos_fuente[marco.fuente]
            escaleras, problemas = separador.separar(fuente.entidades(ids=marco.ids))
            for p in problemas:
                res.agregar(Severidad.ERROR, f"{marco.clave}: {p}")
            for e in escaleras:
                x0 = ctx.nueva_zona_trabajo(e.caja.ancho)
                t = Transformacion.traslacion(x0 - e.caja.xmin, -e.caja.ymin)
                nuevos = ctx.salida.importar(fuente, e.ids, t)
                ctx.bloques.append(Bloque(
                    id=f"escalera_{marco.clave}_{e.titulo}", tipo=TipoBloque.DESPIECE_ESCALERA, ids=nuevos,
                    caja=ctx.salida.caja_de(nuevos), etiqueta=e.titulo, orden=OrdenadorNombres().clave(e.titulo),
                    marco_origen=marco.clave, transformacion=t, grupo="escaleras",
                ))
                total += 1
        res.metricas["escaleras"] = total
        res.agregar(Severidad.INFO, f"{total} escaleras", ", ".join(b.etiqueta for b in ctx.bloques_de(TipoBloque.DESPIECE_ESCALERA)))
        return True
