from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.emparejador_columnas import EmparejadorColumnas
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_marco import TipoMarco


class AgenteVigasCimentacion(AgenteBase):
    """Copia las vigas de cimentación (V-0xx) a la planta de zapatas, tomando como referencia
    las columnas comunes. Si las columnas no coinciden exactamente, no copia nada."""

    nombre = "vigas_cimentacion"
    descripcion = "Copia las vigas V-0xx a la planta de cimentación por columna común"
    requiere = ('planta_cimentacion',)

    TOLERANCIA = 0.001

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        planta = next(iter(ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION)), None)
        if planta is None:
            res.agregar(Severidad.AVISO, "No hay planta de cimentación donde copiar las vigas")
            return False
        marcos, avisos = SelectorFuentes().elegir(ctx.fuentes, TipoMarco.PLANTA_VCIM)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        if not marcos:
            res.agregar(Severidad.AVISO, "No hay planta de vigas de cimentación (V-0xx) en los DWG de CYPE")
            return False
        marco = marcos[0]
        cype = ctx.configuracion.cype
        fuente = ctx.documentos_fuente[marco.fuente]
        emp = EmparejadorColumnas()
        en_vcim = fuente.entidades(ids=marco.ids)
        cols_vcim, p1 = emp.emparejar(
            [e for e in en_vcim if e.capa == cype.capa_columna], [e for e in en_vcim if e.capa == cype.capa_nombre_columna]
        )
        en_planta = ctx.salida.entidades(ids=planta.ids)
        cols_planta, p2 = emp.emparejar(
            [e for e in en_planta if e.capa == cype.capa_columna], [e for e in en_planta if e.capa == cype.capa_nombre_columna]
        )
        for p in p1 + p2:
            res.agregar(Severidad.AVISO, p)
        traslacion, problemas, comunes = emp.traslacion_comun(cols_planta, cols_vcim, self.TOLERANCIA)
        if traslacion is None:
            res.agregar(
                Severidad.ERROR,
                "Las columnas de la planta de vigas no coinciden con las de la cimentación: no se copian las vigas",
                "; ".join(problemas),
            )
            return True
        for p in problemas:
            res.agregar(Severidad.AVISO, p)
        ids_vigas = [e.id for e in en_vcim if e.capa in cype.capas_vigas_planta]
        nombres = sorted({e.texto_plano.split(":")[0] for e in en_vcim if e.capa == cype.capa_nombre_viga and e.tipo.es_texto})
        fuera = [n for n in nombres if n.startswith("V-") and not n.startswith("V-0")]
        if fuera:
            res.agregar(Severidad.AVISO, "La planta de vigas de cimentación tiene vigas que no empiezan por V-0", ", ".join(fuera))
        t = Transformacion.traslacion(*traslacion)
        nuevos = ctx.salida.importar(fuente, ids_vigas, t)
        planta.ids.extend(nuevos)
        planta.caja = ctx.salida.caja_de(planta.ids)
        res.metricas["columnas_comunes"] = comunes
        res.metricas["vigas"] = len([n for n in nombres if n.startswith("V-")])
        res.agregar(Severidad.INFO, f"Vigas copiadas desde {marco.clave} usando {comunes} columnas comunes", ", ".join(nombres))
        return True
