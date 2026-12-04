from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.buscador_corte import BuscadorCorte
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteAlineadorVigas(AgenteBase):
    """Iguala en altura los despieces de vigas de cada fila (STRETCH), como en las entregas:
    la viga más cargada de la fila es la base; en las demás se alargan solo las líneas verticales
    de referencia para que los ejes (burbujas), las cotas de arriba y las de abajo queden a la
    misma altura. Nunca cambia de tamaño ni deforma nada de CYPE: lo demás solo se traslada.

    Si en un pórtico no hay dónde cortar sin cruzar texto o armado, se deja como está y se avisa.
    """

    nombre = "alineador_vigas"
    descripcion = "Iguala la altura de los despieces de cada fila (STRETCH)"
    requiere = ("compaginador",)

    TOLERANCIA_FILA = 0.05
    MINIMO = 0.01
    PREFIJO_FIJAS = "SEC"  # secciones transversales: acompañan a la viga, no se estiran

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        vigas = [b for b in ctx.bloques_de(TipoBloque.DESPIECE_VIGA) if b.hoja is not None and b.ids]
        if not vigas:
            res.agregar(Severidad.INFO, "No hay despieces de vigas para alinear")
            return None
        buscador = BuscadorCorte(ctx.configuracion.cype.capas_elasticas)
        estiradas, sin_corte = 0, []
        for fila in self._filas(vigas):
            if len(fila) < 2:
                continue
            arriba = max(b.ancla for b in fila)
            abajo = max(b.caja.alto - b.ancla for b in fila)
            for b in fila:
                eje = b.caja.ymax - b.ancla
                hecho = False
                falta_arriba = arriba - b.ancla
                if falta_arriba > self.MINIMO:
                    ok = self._estirar(ctx, buscador, b, eje, b.caja.ymax, falta_arriba, arriba_del_eje=True)
                    hecho |= ok
                    if not ok:
                        sin_corte.append(f"{b.etiqueta} (arriba)")
                falta_abajo = abajo - (b.caja.ymax - b.ancla - b.caja.ymin)
                if falta_abajo > self.MINIMO:
                    ok = self._estirar(ctx, buscador, b, eje, b.caja.ymin, falta_abajo, arriba_del_eje=False)
                    hecho |= ok
                    if not ok:
                        sin_corte.append(f"{b.etiqueta} (abajo)")
                b.caja = ctx.salida.caja_de(b.ids)
                b.ancla = b.caja.ymax - eje
                estiradas += int(hecho)
        res.metricas["despieces estirados"] = estiradas
        res.agregar(Severidad.INFO, f"{estiradas} despieces igualados en altura con su fila")
        if sin_corte:
            res.agregar(
                Severidad.AVISO,
                f"{len(sin_corte)} estiramientos no se hicieron: no hay una franja que solo crucen líneas de referencia",
                "; ".join(sin_corte[:20]),
            )
        return True

    def _filas(self, vigas: list[Bloque]) -> list[list[Bloque]]:
        filas: list[list[Bloque]] = []
        for b in sorted(vigas, key=lambda v: (v.hoja, -(v.caja.ymax - v.ancla))):
            eje = b.caja.ymax - b.ancla
            ultima = filas[-1] if filas else None
            if ultima and ultima[0].hoja == b.hoja and abs((ultima[0].caja.ymax - ultima[0].ancla) - eje) <= self.TOLERANCIA_FILA:
                ultima.append(b)
            else:
                filas.append([b])
        return filas

    def _estirar(
        self, ctx: ContextoEjecucion, buscador: BuscadorCorte, b: Bloque, eje: float, borde: float, dy: float,
        arriba_del_eje: bool,
    ) -> bool:
        ents = ctx.salida.entidades(ids=b.ids)
        cuerpo = [e for e in ents if not e.capa.startswith(self.PREFIJO_FIJAS) and e.caja is not None]
        corte = buscador.buscar(cuerpo, eje, borde)
        if corte is None:
            return False
        elasticas = buscador.cruzan(cuerpo, corte)
        ids_elasticas = {e.id for e in elasticas}
        if arriba_del_eje:
            # Se baja todo lo que está bajo el corte (incluidas las secciones) y luego se sube el
            # pórtico entero: en neto sube solo lo de arriba y la viga queda en su fila.
            fijas = [e.id for e in ents if e.capa.startswith(self.PREFIJO_FIJAS)]
            debajo = [e.id for e in cuerpo if e.id not in ids_elasticas and e.caja.ymax <= corte + 1e-9] + fijas
            ctx.salida.estirar_vertical(debajo, list(ids_elasticas), corte, -dy)
            ctx.salida.transformar(b.ids, Transformacion.traslacion(0.0, dy))
        else:
            debajo = [e.id for e in cuerpo if e.id not in ids_elasticas and e.caja.ymax <= corte + 1e-9]
            ctx.salida.estirar_vertical(debajo, list(ids_elasticas), corte, -dy)
        return True
