from __future__ import annotations

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.config_columnas import ConfigColumnas
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.despiece_columna import DespieceColumna
from planos.core.modelos.despiece_exportado import DespieceExportado
from planos.core.modelos.punto import Punto
from planos.core.modelos.seccion_columna import SeccionColumna
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.ordenador_nombres import OrdenadorNombres
from planos.core.servicios.selector_secciones_columna import SelectorSeccionesColumna
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.tipo_bloque import TipoBloque


class ArmadorColumnas:
    """Arma el despiece de una columna como en las entregas: vista YY con sus niveles, la sección
    arriba y el título abajo. Cada parte de CYPE se traslada completa; no se cambia ningún dato."""

    CAPA_TITULO = "TEXTO"
    NOTA_ESTRIBOS = ("SEPARACION DE ESTRIBOS", "SEGUN ALZADO")

    def __init__(self, ctx: ContextoEjecucion, autor: str) -> None:
        self._ctx = ctx
        self._autor = autor
        self._cfg: ConfigColumnas = ctx.configuracion.columnas
        self._selector = SelectorSeccionesColumna()

    def armar(self, fuente: IDocumentoDibujo, exportado: DespieceExportado) -> Bloque:
        d, cfg, sal = exportado.despiece, self._cfg, self._ctx.salida
        x0 = self._ctx.nueva_zona_trabajo(d.caja.ancho)
        # Todo se arma en coordenadas de CYPE y se lleva a la zona de trabajo con la misma traslación.
        base = Transformacion.traslacion(x0 - d.caja.xmin, -d.y_base)
        nuevos = sal.importar(fuente, d.ids_vista + d.ids_cotas_nivel, base)
        ocupado = [e.caja for e in fuente.entidades(ids=d.ids_vista + d.ids_cotas_nivel) if e.tipo.es_texto and e.caja]
        if d.niveles_distintos:
            nuevos += self._nombres_nivel(fuente, exportado, base)
        distintas = self._selector.distintas(d)
        techo = d.caja_vista.ymax
        for s in distintas:
            techo = self._seccion(fuente, s, d.x_eje_vista, techo, len(distintas) > 1, base, nuevos)
            if len(distintas) > 1:
                nuevos += self._marca(fuente, s, d, ocupado, base)
        nuevos.append(self._titulo(exportado, x0, d.caja_vista))
        caja = sal.caja_de(nuevos)
        nombre = "=".join(exportado.nombres)
        return Bloque(
            id=f"columna_{exportado.marco}_{exportado.nombres[0]}", tipo=TipoBloque.DESPIECE_COLUMNA, ids=nuevos, caja=caja,
            etiqueta=nombre, orden=OrdenadorNombres().clave(exportado.nombres[0]), marco_origen=exportado.marco,
            transformacion=base, grupo="columnas", ancla=caja.ymax,  # la base (y=0) de todas a la misma altura
        )

    def _seccion(
        self, fuente: IDocumentoDibujo, s: SeccionColumna, x_eje: float, techo: float, con_titulo: bool,
        base: Transformacion, nuevos: list[str],
    ) -> float:
        """Pone la sección encima de lo que haya, sobre el eje de la columna. Devuelve el nuevo techo."""
        ids = s.ids + (s.ids_titulo if con_titulo else ())
        caja = fuente.caja_de(ids)
        contorno = self._contorno(fuente, s)
        dx, dy = x_eje - contorno.centro.x, techo + self._cfg.separacion_secciones - caja.ymin
        nuevos += self._ctx.salida.importar(fuente, ids, Transformacion.traslacion(dx, dy).luego(base))
        return caja.ymax + dy

    def _contorno(self, fuente: IDocumentoDibujo, s: SeccionColumna) -> Caja:
        capas = self._ctx.configuracion.cype.capas_contorno_seccion_columna
        cajas = [e.caja for e in fuente.entidades(ids=s.ids) if e.capa in capas and e.caja]
        return Caja.union(cajas) if cajas else s.caja

    def _nombres_nivel(self, fuente: IDocumentoDibujo, exportado: DespieceExportado, base: Transformacion) -> list[str]:
        """Los nombres de nivel van junto a sus cotas solo si no dicen lo mismo (si no, sobran)."""
        d = exportado.despiece
        dx = fuente.caja_de(d.ids_cotas_nivel).xmin - self._cfg.separacion_nombre_nivel - fuente.caja_de(d.ids_nombres_nivel).xmax
        return self._ctx.salida.importar(fuente, d.ids_nombres_nivel, Transformacion.traslacion(dx, 0.0).luego(base))

    def _marca(
        self, fuente: IDocumentoDibujo, s: SeccionColumna, d: DespieceColumna, ocupado: list[Caja], base: Transformacion
    ) -> list[str]:
        """Las marcas de corte vienen sobre la vista XX: se pasan a la YY, corriendo cada lado lo
        mínimo para no tapar un texto ni el concreto."""
        nuevos: list[str] = []
        dx = d.x_eje_vista - d.x_eje_omitido
        marcas = [e for e in fuente.entidades(ids=s.ids_marca) if e.caja is not None]
        for lado in (-1, 1):
            propias = [e for e in marcas if (e.caja.centro.x - d.x_eje_omitido) * lado > 0]
            if propias:
                caja = Caja.union(e.caja for e in propias).desplazada(dx, 0.0)
                final = dx + self._corrimiento(caja, [d.caja_cuerpo, *ocupado])
                nuevos += self._ctx.salida.importar(
                    fuente, [e.id for e in propias], Transformacion.traslacion(final, 0.0).luego(base))
        return nuevos

    def _corrimiento(self, marca: Caja, ocupado: list[Caja]) -> float:
        """El corrimiento más corto (a cualquier lado) con menos solapes."""
        pasos = int(self._cfg.corrimiento_maximo_marca / self._cfg.paso_marca) + 1
        opciones = sorted((signo * k * self._cfg.paso_marca for k in range(pasos) for signo in (1, -1)), key=abs)
        return min(opciones, key=lambda o: sum(marca.desplazada(o, 0.0).se_solapa(c) for c in ocupado))

    def _titulo(self, exportado: DespieceExportado, x0: float, vista: Caja) -> str:
        cfg, d = self._cfg, exportado.despiece
        lineas = ["DESPIECE DE COLUMNAS"]
        n = cfg.nombres_por_linea
        for i in range(0, len(exportado.nombres), n):
            sigue = "=" if i + n < len(exportado.nombres) else ""
            lineas.append("=".join(exportado.nombres[i:i + n]) + sigue)
        if self._selector.separacion_variable(d):
            lineas += self.NOTA_ESTRIBOS
        x = x0 - d.caja.xmin + d.x_eje_vista
        y = vista.ymin - d.y_base - cfg.separacion_titulo
        return self._ctx.salida.agregar_mtexto(
            "\\P".join(lineas), Punto(x, y), cfg.altura_titulo, cfg.estilo, self.CAPA_TITULO, self._autor, AlineacionTexto.CENTRO_ARRIBA)
