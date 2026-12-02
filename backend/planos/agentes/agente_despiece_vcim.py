from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.agentes.armador_porticos import ArmadorPorticos
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.servicios.separador_porticos import SeparadorPorticos
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_marco import TipoMarco


class AgenteDespieceVcim(AgenteBase):
    """Despiece de vigas de cimentación: refleja solo el croquis para que la columna quede hacia
    arriba (la viga se ve como límite inferior). Si no hay despiece, avisa y sigue."""

    nombre = "despiece_vcim"
    descripcion = "Prepara el despiece de vigas de cimentación (espejo del croquis)"

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        marcos, avisos = SelectorFuentes().elegir(ctx.fuentes, TipoMarco.DESPIECE_VCIM)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        if not marcos:
            res.agregar(Severidad.AVISO, "FALTA el despiece de vigas de cimentación (V-0xx) en los DWG de CYPE")
            return False
        separador = SeparadorPorticos(ctx.configuracion.cype.capa_portico)
        armador = ArmadorPorticos(ctx)
        cype = ctx.configuracion.cype
        total = 0
        for marco in marcos:
            fuente = ctx.documentos_fuente[marco.fuente]
            ents = [e for e in fuente.entidades(ids=marco.ids) if not cype.es_mobiliario(e.capa)]
            porticos, sin_asignar, problemas = separador.separar(ents)
            for p in problemas:
                res.agregar(Severidad.ERROR, f"{marco.clave}: {p}")
            if sin_asignar:
                res.agregar(Severidad.ERROR, f"{marco.clave}: {len(sin_asignar)} entidades sin pórtico asignado")
            for portico in porticos:
                bloque, avisos_p = armador.armar(fuente, portico, TipoBloque.DESPIECE_VCIM, marco.clave, True)
                bloque.grupo = "vcim"
                ctx.bloques.append(bloque)
                for a in avisos_p:
                    res.agregar(Severidad.AVISO, a)
                total += 1
        res.metricas["porticos"] = total
        sin_cero = sorted({v for b in ctx.bloques_de(TipoBloque.DESPIECE_VCIM) for v in b.etiqueta.split("(")[-1].rstrip(")").split(", ") if v and not v.startswith("V-0")})
        if sin_cero:
            res.agregar(Severidad.AVISO, "Vigas de cimentación sin el prefijo V-0 (se reconocieron por el nombre del archivo)", ", ".join(sin_cero))
        nombres = sorted({v for b in ctx.bloques_de(TipoBloque.DESPIECE_VCIM) for v in b.etiqueta.split("(")[-1].rstrip(")").split(", ") if v})
        res.agregar(Severidad.INFO, f"{total} pórticos de cimentación con croquis reflejado", ", ".join(nombres))
        return True
