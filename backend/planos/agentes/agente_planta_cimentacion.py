from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_marco import TipoMarco


class AgentePlantaCimentacion(AgenteBase):
    """Lleva la planta de cimentación de CYPE al plano. Quita las vigas que trae CYPE
    (el usuario las reemplaza por sus vigas V-0xx). Todo lo demás pasa sin cambios."""

    nombre = "planta_cimentacion"
    descripcion = "Toma la planta de cimentación de CYPE sin sus vigas"
    requiere = ('inventario',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        marcos, avisos = SelectorFuentes().elegir(ctx.fuentes, TipoMarco.PLANTA_CIMENTACION)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        if not marcos:
            res.agregar(Severidad.AVISO, "No hay planta de cimentación en los DWG de CYPE")
            return False
        cype = ctx.configuracion.cype
        # CYPE reparte la cimentación en varios marcos: uno con la planta y otros con los despieces.
        plantas = [m for m in marcos if ctx.documentos_fuente[m.fuente].entidades(ids=m.ids, capas=[cype.capa_contorno_zapata])]
        if len(plantas) > 1:
            res.agregar(Severidad.AVISO, f"Hay {len(plantas)} plantas de cimentación; se usa la primera")
        marco = (plantas or marcos)[0]
        fuente = ctx.documentos_fuente[marco.fuente]
        entidades = fuente.entidades(ids=marco.ids)
        nucleo = [e.caja for e in entidades if e.capa in (cype.capa_contorno_zapata, cype.capa_columna) and e.caja]
        if not nucleo:
            res.agregar(Severidad.ERROR, "El marco de cimentación no tiene zapatas ni columnas")
            return False
        region = Caja.union(nucleo).ampliada(0.4)
        planta, vigas, mobiliario = [], 0, 0
        for e in entidades:
            if e.caja is None:
                continue
            # Las anotaciones de zapata (ZAP_*) son de la planta aunque queden un poco por fuera.
            if not region.contiene_punto(e.caja.centro) and not e.capa.startswith("ZAP_"):
                continue
            if e.capa.startswith(cype.prefijos_despiece_cimentacion):
                continue  # pertenece a los despieces de zapatas (otro agente)
            if cype.es_mobiliario(e.capa):
                mobiliario += 1
            elif e.capa in cype.capas_vigas_planta:
                vigas += 1
            else:
                planta.append(e.id)
        caja_planta = fuente.caja_de(planta)
        x0 = ctx.nueva_zona_trabajo(caja_planta.ancho)
        t = Transformacion.traslacion(x0 - caja_planta.xmin, -caja_planta.ymin)
        nuevos = ctx.salida.importar(fuente, planta, t)
        ctx.bloques.append(
            Bloque(
                id="planta_cimentacion",
                tipo=TipoBloque.PLANTA_CIMENTACION,
                ids=nuevos,
                caja=ctx.salida.caja_de(nuevos),
                etiqueta="PLANTA DE CIMENTACION",
                orden=(0,),
                piso=0,
                marco_origen=marco.clave,
                transformacion=t,
                grupo="cimentacion",
            )
        )
        res.metricas["entidades"] = len(nuevos)
        res.metricas["vigas_cype_quitadas"] = vigas
        res.agregar(Severidad.INFO, f"Planta de cimentación tomada de {marco.clave}: {len(nuevos)} entidades")
        res.agregar(Severidad.INFO, f"Se quitaron {vigas} entidades de vigas de CYPE (se reemplazan por las V-0xx)")
        return True
