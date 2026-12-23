from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.hoja import Hoja
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.severidad import Severidad


class AgenteRotulos(AgenteBase):
    """Marco y rótulo de cada hoja con los datos de ESTE proyecto (nunca copiados de otro):
    numeración E1..En, código, contenido real de la hoja, profesionales, dirección y año.
    Las hojas con algo de cimentación llevan doble firma (casilla del geotecnista)."""

    nombre = "rotulos"
    descripcion = "Dibuja marco y rótulo de cada hoja con la numeración final"
    requiere = ('compaginador',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        if not ctx.hojas:
            res.agregar(Severidad.ERROR, "No hay hojas para rotular")
            return False
        d = ctx.datos
        if not d.codigo:
            res.agregar(Severidad.ERROR, "Falta el código del proyecto")
        if ctx.proyecto.codigo and d.codigo != ctx.proyecto.codigo:
            res.agregar(Severidad.ERROR, f"El código del rótulo ({d.codigo}) no es el de la carpeta ({ctx.proyecto.codigo})")
        if not d.lineas_proyecto or not any(l.strip() for l in d.lineas_proyecto):
            res.agregar(Severidad.AVISO, "Falta el nombre/dirección del proyecto en el rótulo")
        if not d.disenador:
            res.agregar(Severidad.AVISO, "Falta el nombre del diseñador en el rótulo")
        self._preparar_capas(ctx, "ROTULO", "ROTULO-BORDE")
        self._cfg = ctx.configuracion.rotulo
        ctx.salida.asegurar_estilo_texto(ctx.configuracion.estilos_texto[self._cfg["estilo"]])
        for hoja in ctx.hojas:
            self._hoja(ctx, hoja)
        dobles = sum(1 for h in ctx.hojas if h.requiere_doble_firma)
        res.metricas["hojas"] = len(ctx.hojas)
        res.metricas["hojas_doble_firma"] = dobles
        res.agregar(Severidad.INFO, f"{len(ctx.hojas)} hojas rotuladas (E1–E{len(ctx.hojas)}); {dobles} con doble firma; código {d.codigo_rotulo}")
        return True

    # ------------------------------------------------------------------------------------
    def _rect(self, ctx, x0, y0, x1, y1, capa, ancho: float = 0.0) -> None:
        pts = [Punto(x0, y0), Punto(x1, y0), Punto(x1, y1), Punto(x0, y1)]
        ctx.salida.agregar_polilinea(pts, capa, self.nombre, cerrada=True, ancho=ancho)

    def _txt(self, ctx, texto, x, y, h, alin=AlineacionTexto.IZQUIERDA_ARRIBA) -> None:
        ctx.salida.agregar_texto(texto, Punto(x, y), h, self._cfg["estilo"], "ROTULO", self.nombre, alin)

    def _hoja(self, ctx: ContextoEjecucion, hoja: Hoja) -> None:
        cfg, conf_h = self._cfg, ctx.configuracion.hoja
        p = hoja.caja_papel
        self._rect(ctx, p.xmin, p.ymin, p.xmax, p.ymax, "ROTULO-BORDE")
        m = conf_h.margen_marco
        ix0, iy0, ix1, iy1 = p.xmin + m, p.ymin + m, p.xmax - m, p.ymax - m
        grueso = float(cfg.get("ancho_marco", 0.0))
        self._rect(ctx, ix0, iy0, ix1, iy1, "ROTULO", grueso)
        alto, borde = float(cfg["alto"]), float(cfg["borde_casilla"])
        casillas = [c for c in cfg["casillas"] if hoja.requiere_doble_firma or not c.get("solo_doble_firma")]
        derecha = ix1 - borde
        posiciones = {}
        for c in reversed(casillas):
            izquierda = derecha - float(c["ancho"])
            posiciones[c["clave"]] = (izquierda, derecha)
            derecha = izquierda - borde
        self._rect(ctx, derecha, iy0, ix1, iy0 + alto, "ROTULO", grueso)
        y0, y1 = iy0 + 0.146, iy0 + alto - 0.116
        for clave, (a, b) in posiciones.items():
            if clave != "fecha_version":
                self._rect(ctx, a, y0, b, y1, "ROTULO")
            getattr(self, f"_casilla_{clave}")(ctx, hoja, a, b, y0, y1)

    def _titulo(self, ctx, texto, a, y1) -> None:
        self._txt(ctx, texto, a + 0.115, y1 - 0.05, float(self._cfg["altura_titulo"]))

    def _casilla_fecha_version(self, ctx, hoja, a, b, y0, y1) -> None:
        d = ctx.datos
        medio_x, medio_y = (a + b) / 2, (y0 + y1) / 2
        celdas = [
            ("FECHA:", d.anio, a, medio_y + 0.075, medio_x - 0.075, y1),
            ("VERSION:", d.version, medio_x + 0.075, medio_y + 0.075, b, y1),
            ("CODIGO:", d.codigo_rotulo, a, y0, medio_x - 0.075, medio_y - 0.075),
            ("ESCALA:", d.escala, medio_x + 0.075, y0, b, medio_y - 0.075),
        ]
        for titulo, valor, x0, ya, x1, yb in celdas:
            self._rect(ctx, x0, ya, x1, yb, "ROTULO")
            self._titulo(ctx, titulo, x0, yb)
            self._txt(ctx, valor, (x0 + x1) / 2, (ya + yb) / 2 - 0.12, float(self._cfg["altura_valor"]), AlineacionTexto.CENTRO_MEDIO)

    def _casilla_contenido(self, ctx, hoja, a, b, y0, y1) -> None:
        self._titulo(ctx, "CONTENIDO:", a, y1)
        h = float(self._cfg["altura_lista"])
        for i, linea in enumerate(hoja.contenido):
            self._txt(ctx, f"-   {linea}", a + 0.2, y1 - 0.35 - i * 0.19, h)

    def _firma(self, ctx, titulo, nombre, matricula, a, b, y0, y1) -> None:
        self._titulo(ctx, titulo, a, y1)
        ctx.salida.agregar_linea(Punto(a + 0.375, y0 + 0.517), Punto(b - 0.375, y0 + 0.517), "ROTULO", self.nombre)
        h = float(self._cfg["altura_lista"])
        if nombre:
            self._txt(ctx, nombre, (a + b) / 2, y0 + 0.36, h, AlineacionTexto.CENTRO_MEDIO)
        if matricula:
            self._txt(ctx, f"MAT. {matricula}", (a + b) / 2, y0 + 0.17, h, AlineacionTexto.CENTRO_MEDIO)

    def _casilla_geotecnista(self, ctx, hoja, a, b, y0, y1) -> None:
        d = ctx.datos
        self._firma(ctx, "GEOTECNISTA:", d.geotecnista, d.matricula_geotecnista, a, b, y0, y1)

    def _casilla_disenador(self, ctx, hoja, a, b, y0, y1) -> None:
        d = ctx.datos
        self._firma(ctx, "DISEÑADOR:", d.disenador, d.matricula_disenador, a, b, y0, y1)

    def _casilla_proyecto(self, ctx, hoja, a, b, y0, y1) -> None:
        self._titulo(ctx, "PROYECTO:", a, y1)
        h = float(self._cfg["altura_lista"])
        lineas = [l for l in ctx.datos.lineas_proyecto if l.strip()]
        for i, linea in enumerate(lineas[:6]):
            self._txt(ctx, linea.upper(), (a + b) / 2, y1 - 0.45 - i * 0.19, h, AlineacionTexto.CENTRO_MEDIO)
        self._txt(ctx, hoja.nombre, b - 0.3, y0 + 0.08, float(self._cfg["altura_titulo"]), AlineacionTexto.CENTRO_ABAJO)
