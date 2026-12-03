from __future__ import annotations

from collections import Counter

from planos.agentes.agente_base import AgenteBase
from planos.agentes.armador_porticos import ArmadorPorticos
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.servicios.separador_porticos import SeparadorPorticos
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_marco import TipoMarco


class AgenteDiagramadorVigas(AgenteBase):
    """Prepara los despieces de vigas de los pisos (V-1xx, V-2xx...) como bloques ordenados por
    piso y número; mueve el nombre del pórtico junto al primer eje. El compaginador arma las
    filas alineadas por arriba y, si una no cabe, adelanta otra del mismo piso."""

    nombre = "diagramador_vigas"
    descripcion = "Ordena los despieces de vigas por piso y número"
    requiere = ('inventario',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        marcos, avisos = SelectorFuentes().elegir_por_nombre(ctx.fuentes, TipoMarco.DESPIECE_VIGAS)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        if not marcos:
            res.agregar(Severidad.AVISO, "No hay despieces de vigas de pisos en los DWG de CYPE")
            return False
        cype = ctx.configuracion.cype
        separador = SeparadorPorticos(
            ctx.configuracion.cype.capa_portico,
            ctx.configuracion.cype.capa_contorno_viga_alzado,
            ctx.configuracion.cype.capa_contorno_viga_acero,
        )
        metalicas: list[str] = []
        armador = ArmadorPorticos(ctx)
        vistas: set[str] = set()
        por_piso: Counter = Counter()
        for marco in marcos:
            fuente = ctx.documentos_fuente[marco.fuente]
            ents = [e for e in fuente.entidades(ids=marco.ids) if not cype.es_mobiliario(e.capa)]
            porticos, sin_asignar, problemas = separador.separar(ents)
            for p in problemas:
                res.agregar(Severidad.ERROR, f"{marco.clave}: {p}")
            if sin_asignar:
                res.agregar(Severidad.ERROR, f"{marco.clave}: {len(sin_asignar)} entidades sin pórtico asignado")
            for portico in porticos:
                if portico.sin_dibujo:
                    res.agregar(Severidad.AVISO, f"{marco.clave} {portico.etiqueta}: CYPE dejó solo la etiqueta, sin dibujo; se omite")
                    continue
                if portico.es_metalico:
                    metalicas += list(portico.vigas) or [portico.etiqueta]
                    continue  # regla del usuario: las vigas metálicas siempre se eliminan
                if portico.es_mixto:
                    res.agregar(Severidad.AVISO, f"{marco.clave} {portico.etiqueta}: mezcla vigas de concreto y metálicas; "
                                "se deja completo para no desarmar el dibujo de CYPE", ", ".join(portico.vigas))
                if portico.vigas and all(v.startswith("V-0") for v in portico.vigas):
                    continue  # vigas de cimentación: las arma el agente despiece_vcim
                if portico.vigas and set(portico.vigas) <= vistas:
                    res.agregar(Severidad.AVISO, f"{marco.clave} {portico.etiqueta}: ya está en un DWG más reciente; se omite")
                    continue
                vistas |= set(portico.vigas)
                bloque, avisos_p = armador.armar(fuente, portico, TipoBloque.DESPIECE_VIGA, marco.clave, False)
                ctx.bloques.append(bloque)
                por_piso[bloque.piso] += 1
                for a in avisos_p:
                    res.agregar(Severidad.AVISO, a)
        if metalicas:
            res.agregar(Severidad.INFO, f"Se eliminaron {len(metalicas)} vigas metálicas (regla del usuario)", ", ".join(metalicas))
        res.metricas["vigas_metalicas_eliminadas"] = len(metalicas)
        res.metricas["porticos"] = sum(por_piso.values())
        res.agregar(Severidad.INFO, "Pórticos por piso: " + ", ".join(f"piso {p}: {n}" for p, n in sorted(por_piso.items())))
        res.agregar(
            Severidad.INFO,
            "Pendiente acordado: compactar/estirar en altura con STRETCH para igualar la fila (hoy las filas se alinean por arriba)",
        )
        return True
