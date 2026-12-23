from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.asignador_cotas import AsignadorCotas
from planos.core.servicios.asignador_por_etiquetas import AsignadorPorEtiquetas
from planos.core.servicios.ordenador_nombres import OrdenadorNombres
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad
from planos.core.tipos.tipo_marco import TipoMarco


class AgenteDespieceZapatas(AgenteBase):
    """Separa el despiece de cada zapata (como un todo, sin desarmarlo) y lo entrega ordenado
    por número; el compaginador los acomoda para que ocupen el menor espacio."""

    nombre = "despiece_zapatas"
    descripcion = "Separa y ordena el despiece de cada zapata"
    requiere = ('planta_cimentacion',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        planta = next(iter(ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION)), None)
        if planta is None:
            res.agregar(Severidad.AVISO, "No hay marco de cimentación con despieces")
            return False
        cype = ctx.configuracion.cype
        nombre_fuente = planta.marco_origen.split("#")[0]
        fuente = ctx.documentos_fuente[nombre_fuente]
        # Los despieces pueden venir en el mismo marco de la planta o repartidos en otros.
        marcos = [m for f in ctx.fuentes if f.nombre == nombre_fuente for m in f.marcos if m.tipo is TipoMarco.PLANTA_CIMENTACION]
        marco = next(m for m in marcos if m.clave == planta.marco_origen)
        entidades = fuente.entidades(ids=[i for m in marcos for i in m.ids])
        nucleo = [e.caja for e in entidades if e.capa in (cype.capa_contorno_zapata, cype.capa_columna) and e.caja]
        region_planta = Caja.union(nucleo).ampliada(0.4)
        cargas = [e for e in entidades if e.capa in cype.capas_cuadro_cargas]
        if cargas:
            res.agregar(Severidad.INFO, f"El marco trae el cuadro de cargas a cimentación ({len(cargas)} entidades): no se incluye (no pactado)")
        despiece = [
            e for e in entidades
            if e.caja is not None
            and e.capa not in cype.capas_cuadro_cargas
            and not e.capa.startswith(cype.prefijos_planta_cimentacion)
            and not cype.es_mobiliario(e.capa)
            and (e.capa.startswith(cype.prefijos_despiece_cimentacion) or not region_planta.contiene_punto(e.caja.centro))
        ]
        textos = [e for e in despiece if e.capa == cype.capa_referencia_cimentacion and e.tipo.es_texto and e.puntos]
        if not textos:
            res.agregar(Severidad.AVISO, "El marco de cimentación no trae despieces de zapatas")
            return False
        etiquetas, ids_etiquetas, extra = self._unir_renglones(textos)
        segundos_renglones = {i for lista in extra.values() for i in lista}
        despiece = [e for e in despiece if e.id not in segundos_renglones]
        cotas = [e for e in despiece if e.tipo is TipoEntidad.COTA]
        prolongaciones = [e for e in despiece if e.tipo is TipoEntidad.LINEA and e.capa == cype.capa_cotas_cimentacion] if cotas else []
        aparte = {e.id for e in cotas + prolongaciones}
        grupos, sin_asignar, problemas = AsignadorPorEtiquetas().asignar(
            etiquetas, [e for e in despiece if e.id not in aparte], ids_etiquetas
        )
        sin_asignar += AsignadorCotas().asignar(grupos, cotas, [e for e in despiece if e.id not in aparte])
        sin_asignar += AsignadorCotas().asignar_prolongaciones(grupos, prolongaciones, cotas)
        for g in grupos:
            g.ids += extra.get(g.etiqueta, [])
        for p in problemas:
            res.agregar(Severidad.ERROR, p)
        if sin_asignar:
            por_id = {e.id: e for e in despiece}
            detalle = "; ".join(
                f"{por_id[i].capa} {por_id[i].tipo.value} '{(por_id[i].texto_plano or '')[:20]}' en "
                f"({por_id[i].caja.centro.x:.2f}, {por_id[i].caja.centro.y:.2f})"
                for i in sin_asignar[:12] if i in por_id and por_id[i].caja
            )
            res.agregar(Severidad.ERROR, f"{len(sin_asignar)} entidades del despiece no se pudieron asignar a ninguna zapata",
                        "No se omite nada en silencio. " + detalle)
        orden = OrdenadorNombres()
        for g in sorted(grupos, key=lambda g: orden.clave(g.etiqueta)):
            if not g.ids:
                res.agregar(Severidad.ERROR, f"La etiqueta {g.etiqueta} no tiene dibujo de despiece")
                continue
            caja = fuente.caja_de(g.ids)
            x0 = ctx.nueva_zona_trabajo(caja.ancho)
            t = Transformacion.traslacion(x0 - caja.xmin, -caja.ymin)
            nuevos = ctx.salida.importar(fuente, g.ids, t)
            ctx.bloques.append(Bloque(
                id=f"despiece_{g.etiqueta}", tipo=TipoBloque.DESPIECE_ZAPATA, ids=nuevos, caja=ctx.salida.caja_de(nuevos),
                etiqueta=g.etiqueta, orden=orden.clave(g.etiqueta), piso=0, marco_origen=marco.clave,
                transformacion=t, grupo="zapatas",
            ))
        nombres_despiece = {n.strip() for g in grupos for n in g.etiqueta.replace(" y ", ",").split(",")}
        nombres_planta = {n for z in ctx.zapatas for n in z.etiqueta.split("=")}
        if ctx.zapatas and nombres_despiece != nombres_planta:
            res.agregar(
                Severidad.AVISO,
                "Las zapatas de la planta y las de los despieces no coinciden",
                f"solo en planta: {sorted(nombres_planta - nombres_despiece)}; solo en despiece: {sorted(nombres_despiece - nombres_planta)}",
            )
        res.metricas["despieces"] = len(grupos)
        res.agregar(Severidad.INFO, f"{len(grupos)} despieces de zapata en orden: " + ", ".join(sorted((g.etiqueta for g in grupos), key=orden.clave)))
        return True

    @staticmethod
    def _unir_renglones(textos):
        """CYPE parte etiquetas largas en dos renglones ("C13 y" / "C16"): se unen en una sola.
        Devuelve (etiquetas, ids de etiqueta, ids extra por etiqueta)."""
        ordenados = sorted(textos, key=lambda e: (-e.puntos[0].y, e.puntos[0].x))
        usados: set[str] = set()
        etiquetas, ids, extra = [], [], {}
        for t in ordenados:
            if t.id in usados:
                continue
            texto = t.texto_plano.strip()
            propios: list[str] = []
            actual = t
            while texto.endswith((" y", ",")):
                siguiente = next(
                    (u for u in ordenados if u.id not in usados and u.id != actual.id
                     and 0 < actual.puntos[0].y - u.puntos[0].y <= 0.35
                     and abs(u.puntos[0].x - actual.puntos[0].x) <= 0.6),
                    None,
                )
                if siguiente is None:
                    break
                texto = f"{texto} {siguiente.texto_plano.strip()}"
                propios.append(siguiente.id)
                usados.add(siguiente.id)
                actual = siguiente
            usados.add(t.id)
            etiquetas.append((texto, t.puntos[0]))
            ids.append(t.id)
            extra[texto] = propios
        return etiquetas, ids, extra
