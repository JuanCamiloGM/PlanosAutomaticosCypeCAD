from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteCotasCimentacion(AgenteBase):
    """Acota cada zapata en los dos sentidos (ancho y largo) en la capa ACOTA, eligiendo el lado
    donde la cota no se monta sobre otra zapata, columna u otra cota."""

    nombre = "cotas_cimentacion"
    descripcion = "Acota las zapatas en ambos sentidos"
    requiere = ('zapatas',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        planta = next(iter(ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION)), None)
        if planta is None or not ctx.zapatas:
            res.agregar(Severidad.AVISO, "No hay zapatas completadas para acotar")
            return False
        cfg = ctx.configuracion
        self._preparar_capas(ctx, cfg.capa_cotas)
        ctx.salida.asegurar_estilo_texto(cfg.estilos_texto[cfg.estilos_cota[cfg.cota_general].estilo_texto])
        ctx.salida.asegurar_estilo_cota(cfg.estilos_cota[cfg.cota_general])
        d = cfg.zapatas.desfase_cota
        ocupado: list[Caja] = [z.caja for z in ctx.zapatas]
        ocupado += [
            e.caja for e in ctx.salida.entidades(ids=planta.ids, capas=[cfg.cype.capa_columna]) if e.caja
        ]
        conflictos = 0
        for z in ctx.zapatas:
            c = z.caja
            propias = [z.caja]
            # Ancho (cota horizontal): abajo o arriba.
            opciones_h = [
                (Punto(c.xmin, c.ymin - d), Caja(c.xmin, c.ymin - d - 0.15, c.xmax, c.ymin - 0.01)),
                (Punto(c.xmin, c.ymax + d), Caja(c.xmin, c.ymax + 0.01, c.xmax, c.ymax + d + 0.15)),
            ]
            ok_h = self._colocar(ctx, planta, Punto(c.xmin, c.ymin), Punto(c.xmax, c.ymin), 0, opciones_h, ocupado, propias)
            opciones_v = [
                (Punto(c.xmin - d, c.ymin), Caja(c.xmin - d - 0.15, c.ymin, c.xmin - 0.01, c.ymax)),
                (Punto(c.xmax + d, c.ymin), Caja(c.xmax + 0.01, c.ymin, c.xmax + d + 0.15, c.ymax)),
            ]
            ok_v = self._colocar(ctx, planta, Punto(c.xmin, c.ymin), Punto(c.xmin, c.ymax), 90, opciones_v, ocupado, propias)
            if not (ok_h and ok_v):
                conflictos += 1
                res.agregar(Severidad.AVISO, f"Zapata {z.etiqueta}: una cota no tiene lado libre; se dejó marcada para revisar")
        planta.caja = ctx.salida.caja_de(planta.ids)
        res.metricas["cotas"] = 2 * len(ctx.zapatas)
        res.metricas["zapatas_con_conflicto"] = conflictos
        return True

    def _colocar(self, ctx, planta, p1, p2, angulo, opciones, ocupado: list[Caja], propias: list[Caja]) -> bool:
        cfg = ctx.configuracion
        for ubicacion, franja in opciones:
            if not any(franja.se_solapa(o) for o in ocupado if o not in propias):
                planta.ids.append(
                    ctx.salida.agregar_cota_lineal(p1, p2, ubicacion, angulo, cfg.cota_general, cfg.capa_cotas, self.nombre)
                )
                ocupado.append(franja)
                return True
        ubicacion, franja = opciones[0]
        planta.ids.append(
            ctx.salida.agregar_cota_lineal(p1, p2, ubicacion, angulo, cfg.cota_general, cfg.capa_cotas, self.nombre)
        )
        self._preparar_capas(ctx, "IA-REVISAR")
        planta.ids.append(ctx.salida.agregar_polilinea(
            [Punto(franja.xmin, franja.ymin), Punto(franja.xmax, franja.ymin), Punto(franja.xmax, franja.ymax), Punto(franja.xmin, franja.ymax)],
            "IA-REVISAR", self.nombre, cerrada=True,
        ))
        ocupado.append(franja)
        return False
