from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class AgenteAchuradoColumnas(AgenteBase):
    """Rellena las columnas de todas las plantas con SOLID en ACHURADO FUERTE, como en la
    plantilla de entrega. Solo columnas rectangulares o circulares; otra forma se reporta."""

    nombre = "achurado_columnas"
    descripcion = "Achura las columnas en planta (SOLID, ACHURADO FUERTE)"
    requiere = ()

    CAPA = "ACHURADO FUERTE"
    TOL = 1e-4

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        plantas = ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION) + ctx.bloques_de(TipoBloque.PLANTA_PISO)
        if not plantas:
            res.agregar(Severidad.AVISO, "No hay plantas con columnas")
            return False
        self._preparar_capas(ctx, self.CAPA)
        capa_col = ctx.configuracion.cype.capa_columna
        total = 0
        for b in plantas:
            n = 0
            for col in ctx.salida.entidades(ids=list(b.ids), capas=[capa_col]):
                nuevo = self._achurar(ctx, col)
                if nuevo is None:
                    res.agregar(Severidad.AVISO, f"{b.etiqueta}: columna de forma especial sin achurar", f"entidad {col.id}")
                    continue
                b.ids.append(nuevo)
                n += 1
            total += n
            res.agregar(Severidad.INFO, f"{b.etiqueta}: {n} columnas achuradas")
        res.metricas["columnas"] = total
        return True

    def _achurar(self, ctx: ContextoEjecucion, col: EntidadDibujo) -> str | None:
        if col.tipo is TipoEntidad.CIRCULO and col.radio:
            return ctx.salida.agregar_achurado_circular(col.puntos[0], col.radio, "SOLID", 1.0, self.CAPA, self.nombre)
        if col.tipo is not TipoEntidad.POLILINEA:
            return None
        pts = list(col.puntos)
        if len(pts) > 1 and pts[0].cerca(pts[-1], self.TOL):
            pts = pts[:-1]
        if len(pts) != 4 or not self._rectangulo(pts):
            return None
        return ctx.salida.agregar_achurado(pts, "SOLID", 1.0, self.CAPA, self.nombre)

    def _rectangulo(self, pts) -> bool:
        for i in range(4):
            a, b, c = pts[i - 1], pts[i], pts[(i + 1) % 4]
            prod = (a.x - b.x) * (c.x - b.x) + (a.y - b.y) * (c.y - b.y)
            if abs(prod) > self.TOL:
                return False
        return True
