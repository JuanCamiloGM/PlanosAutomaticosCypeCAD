from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.ordenador_nombres import OrdenadorNombres
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_marco import TipoMarco


class AgentePlantas(AgenteBase):
    """Lleva cada planta estructural de CYPE al plano, sin su recuadro ni sus tablas."""

    nombre = "plantas"
    descripcion = "Toma las plantas estructurales de cada nivel"
    requiere = ('inventario',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        marcos, avisos = SelectorFuentes().elegir_por_nombre(ctx.fuentes, TipoMarco.PLANTA_PISO)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        if not marcos:
            res.agregar(Severidad.AVISO, "No hay plantas estructurales en los DWG de CYPE")
            return False
        orden = OrdenadorNombres()
        cype = ctx.configuracion.cype
        niveles_vistos: set[str] = set()
        for marco in marcos:
            fuente = ctx.documentos_fuente[marco.fuente]
            ids = [e.id for e in fuente.entidades(ids=marco.ids) if not cype.es_mobiliario(e.capa)]
            caja = fuente.caja_de(ids)
            nivel = marco.titulo or f"Nivel {marco.clave}"
            if nivel in niveles_vistos:
                rango = f"{marco.nombres_vigas[0]}…{marco.nombres_vigas[-1]}" if marco.nombres_vigas else "sin vigas"
                res.agregar(
                    Severidad.AVISO,
                    f"El nivel {nivel} aparece en dos plantas del mismo DWG ({marco.clave}: {rango}); se incluyen ambas",
                    "Si una es la planta de vigas de cimentación, sus vigas deberían llamarse V-0xx",
                )
            niveles_vistos.add(nivel)
            pisos = [p for p in (orden.piso_de_viga(n) for n in marco.nombres_vigas) if p is not None]
            piso = min(pisos) if pisos else 99
            x0 = ctx.nueva_zona_trabajo(caja.ancho)
            t = Transformacion.traslacion(x0 - caja.xmin, -caja.ymin)
            nuevos = ctx.salida.importar(fuente, ids, t)
            ctx.bloques.append(
                Bloque(
                    id=f"planta_{marco.clave}",
                    tipo=TipoBloque.PLANTA_PISO,
                    ids=nuevos,
                    caja=ctx.salida.caja_de(nuevos),
                    etiqueta=nivel,
                    orden=(piso, self._valor_nivel(nivel)),
                    piso=piso,
                    marco_origen=marco.clave,
                    transformacion=t,
                    grupo="plantas",
                )
            )
            res.agregar(Severidad.INFO, f"Planta {nivel} (piso {piso}) tomada de {marco.clave}: {len(nuevos)} entidades")
        res.metricas["plantas"] = len(marcos)
        return True

    @staticmethod
    def _valor_nivel(nivel: str) -> float:
        try:
            return float(nivel.replace("N", "").replace(" ", ""))
        except ValueError:
            return 0.0
