from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.hoja import Hoja
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.empaquetador_estantes import EmpaquetadorEstantes
from planos.core.modelos.pieza_pagina import PiezaPagina
from planos.core.servicios.paginador import Paginador
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteCompaginador(AgenteBase):
    """Acomoda los bloques en hojas, en orden: cimentación (planta, espacio para columnas,
    despieces de zapatas, vigas de cimentación y cuadro), luego plantas de menor a mayor nivel,
    luego vigas por piso y número. Solo traslada bloques completos (no altera su contenido)."""

    nombre = "compaginador"
    descripcion = "Acomoda todo en las hojas en orden ascendente"

    SECCIONES = {
        TipoBloque.PLANTA_CIMENTACION: "cimentacion",
        TipoBloque.RESERVA_COLUMNAS: "cimentacion",
        TipoBloque.DESPIECE_ZAPATA: "cimentacion",
        TipoBloque.DESPIECE_VCIM: "cimentacion",
        TipoBloque.DESPIECE_COLUMNA: "cimentacion",
        TipoBloque.DESPIECE_ESCALERA: "cimentacion",
        TipoBloque.CUADRO_ESPECIFICACIONES: "cimentacion",
        TipoBloque.PLANTA_PISO: "plantas",
        TipoBloque.DESPIECE_VIGA: "vigas",
    }

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        if not ctx.bloques:
            res.agregar(Severidad.ERROR, "No hay nada para acomodar")
            return False
        h = ctx.configuracion.hoja
        ancho_util = h.ancho_papel - 2 * h.margen_marco - 2 * h.margen_interno
        alto_util = h.alto_papel - 2 * h.margen_marco - 2 * h.margen_interno - h.alto_rotulo
        planta = next(iter(ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION)), None)
        if ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA):
            planta = None  # ya están las columnas de CYPE: no hay que reservarles espacio
        if planta is not None:
            # El espacio de columnas ocupa lo que queda libre en la hoja de la planta (con un mínimo).
            minimo = float(ctx.configuracion.rotulo.get("reserva_columnas_alto", 8.0))
            alto_reserva = alto_util - planta.caja.alto - h.separacion_bloques - 0.01
        if planta is not None and alto_reserva < minimo:
            res.agregar(Severidad.AVISO, "No cabe el espacio para columnas en la hoja de la planta de cimentación: "
                        "el despiece de columnas irá en una hoja propia")
        elif planta is not None:
            ctx.bloques.append(Bloque("reserva_columnas", TipoBloque.RESERVA_COLUMNAS, [],
                                      Caja(0, 0, ancho_util, alto_reserva), "ESPACIO PARA DESPIECE DE COLUMNAS",
                                      (0,), 0, grupo="cimentacion"))
        orden_tipos = list(TipoBloque)
        bloques = sorted(ctx.bloques, key=lambda b: (orden_tipos.index(b.tipo), b.orden))
        piezas = [
            PiezaPagina(b.id, b.caja.ancho, b.caja.alto, self._seccion(b), b.grupo or b.tipo.value, b.ancla, b.tipo.value) for b in bloques
        ]
        separaciones = {p.seccion: h.separacion_vigas for p in piezas if p.seccion.startswith("vigas")}
        colocaciones = Paginador(EmpaquetadorEstantes()).paginar(
            piezas, ancho_util, alto_util, h.separacion_bloques, separaciones
        )
        por_id = {b.id: b for b in bloques}
        n_hojas = max(c.hoja for c in colocaciones) + 1
        ctx.hojas = [self._hoja(ctx, i) for i in range(n_hojas)]
        for c in colocaciones:
            b = por_id[c.clave]
            hoja = ctx.hojas[c.hoja]
            destino_x = hoja.caja_util.xmin + c.x
            destino_ytop = hoja.caja_util.ymax + c.y_sup
            dx, dy = destino_x - b.caja.xmin, destino_ytop - b.caja.ymax
            t = Transformacion.traslacion(dx, dy)
            if b.ids:
                ctx.salida.transformar(b.ids, t)
            b.caja = b.caja.desplazada(dx, dy)
            b.transformacion = b.transformacion.luego(t)
            b.hoja = c.hoja
            hoja.tipos.append(b.tipo)
            if c.excede:
                res.agregar(Severidad.AVISO, f"'{b.etiqueta}' es más grande que el área útil de la hoja {hoja.nombre}")
        res.metricas["hojas"] = n_hojas
        res.metricas["bloques"] = len(bloques)
        for hoja in ctx.hojas:
            res.agregar(Severidad.INFO, f"{hoja.nombre}: " + ", ".join(hoja.contenido[:-1]) + (" + doble firma" if hoja.requiere_doble_firma else ""))
        return True

    def _seccion(self, b: Bloque) -> str:
        """Las vigas van de corrido por piso y número: un piso puede empezar donde terminó el anterior."""
        return self.SECCIONES[b.tipo]

    @staticmethod
    def _hoja(ctx: ContextoEjecucion, i: int) -> Hoja:
        h = ctx.configuracion.hoja
        x0 = h.origen_x
        y_top = h.origen_y - i * (h.alto_papel + h.separacion_hojas)
        papel = Caja(x0, y_top - h.alto_papel, x0 + h.ancho_papel, y_top)
        m = h.margen_marco + h.margen_interno
        util = Caja(papel.xmin + m, papel.ymin + m + h.alto_rotulo, papel.xmax - m, papel.ymax - m)
        return Hoja(i + 1, papel, util)
