from __future__ import annotations

import textwrap

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteCuadroEspecificaciones(AgenteBase):
    """Cuadro de parámetros de diseño, materiales y normas con los valores de la memoria de
    cálculo de esta carpeta. Lo que no está en la memoria queda PENDIENTE y va al reporte."""

    nombre = "cuadro_especificaciones"
    descripcion = "Arma el cuadro de especificaciones desde la memoria de cálculo"

    CAPA = "CUADRO-ESPECIFICACIONES"
    PENDIENTE = "PENDIENTE"

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        cfg = ctx.configuracion.cuadro
        valores = ctx.parametros_diseno.valores if ctx.parametros_diseno else {}
        if not valores:
            res.agregar(Severidad.AVISO, "Sin memoria de cálculo: el cuadro se arma con todos los valores PENDIENTE")
        self._preparar_capas(ctx, self.CAPA)
        ctx.salida.asegurar_estilo_texto(ctx.configuracion.estilos_texto[cfg["estilo"]])
        self._ancho = float(cfg["ancho"])
        self._fila = float(cfg["alto_fila"])
        self._h = float(cfg["altura_texto"])
        self._estilo = cfg["estilo"]
        self._ids: list[str] = []
        x0 = ctx.nueva_zona_trabajo(self._ancho)
        self._x0 = x0
        y = 0.0
        pendientes: list[str] = []

        def valor(item: dict) -> str:
            v = valores.get(item["campo"])
            if v is None:
                v = item.get("si_falta", self.PENDIENTE)
                if v == self.PENDIENTE:
                    pendientes.append(item["etiqueta"])
            return v

        y = self._titulo(ctx, y, cfg["titulo_parametros"])
        for item in cfg["parametros"]:
            y = self._fila_doble(ctx, y, item["etiqueta"], valor(item))
        y = self._titulo(ctx, y, cfg["titulo_materiales"])
        y = self._fila_doble(ctx, y, "CONCRETO - ELEMENTO", "f'c (Mpa)")
        for item in cfg["concreto"]:
            y = self._fila_doble(ctx, y, item["etiqueta"], valor(item))
        y = self._fila_doble(ctx, y, "ACERO - ELEMENTO", "fy (Mpa)")
        for item in cfg["acero"]:
            y = self._fila_doble(ctx, y, item["etiqueta"], valor(item))
        y = self._titulo(ctx, y, cfg["titulo_normas"])
        for nota in cfg["normas"]:
            y = self._nota(ctx, y, nota)
        caja = ctx.salida.caja_de(self._ids)
        ctx.bloques.append(Bloque(
            id="cuadro", tipo=TipoBloque.CUADRO_ESPECIFICACIONES, ids=self._ids, caja=caja,
            etiqueta="CUADRO DE ESPECIFICACIONES", orden=(0,), piso=0, grupo="cuadro",
        ))
        if pendientes:
            res.agregar(Severidad.AVISO, f"{len(pendientes)} datos del cuadro quedaron PENDIENTE (no están en la memoria)",
                        "; ".join(pendientes))
        res.metricas["filas"] = len(cfg["parametros"]) + len(cfg["concreto"]) + len(cfg["acero"])
        res.metricas["pendientes"] = len(pendientes)
        return True

    # -- dibujo de la tabla --------------------------------------------------------------
    def _caja(self, ctx, y_sup: float, alto: float, x0: float | None = None, x1: float | None = None) -> None:
        a = self._x0 if x0 is None else x0
        b = self._x0 + self._ancho if x1 is None else x1
        pts = [Punto(a, y_sup), Punto(b, y_sup), Punto(b, y_sup - alto), Punto(a, y_sup - alto)]
        self._ids.append(ctx.salida.agregar_polilinea(pts, self.CAPA, self.nombre, cerrada=True))

    def _lineas(self, texto: str, ancho: float) -> list[str]:
        por_linea = max(8, int(ancho / (self._h * 0.62)))
        return textwrap.wrap(texto, por_linea) or [""]

    def _titulo(self, ctx, y: float, texto: str) -> float:
        alto = self._fila * 1.3
        self._caja(ctx, y, alto)
        self._ids.append(ctx.salida.agregar_texto(
            texto, Punto(self._x0 + self._ancho / 2, y - alto / 2), self._h * 1.3, self._estilo, self.CAPA, self.nombre,
            AlineacionTexto.CENTRO_MEDIO))
        return y - alto

    def _fila_doble(self, ctx, y: float, etiqueta: str, valor: str) -> float:
        corte = self._x0 + self._ancho * 0.6
        izq = self._lineas(etiqueta, self._ancho * 0.6 - 0.1)
        der = self._lineas(valor, self._ancho * 0.4 - 0.1)
        n = max(len(izq), len(der))
        alto = self._fila * n
        self._caja(ctx, y, alto, self._x0, corte)
        self._caja(ctx, y, alto, corte, self._x0 + self._ancho)
        for i, linea in enumerate(izq):
            self._ids.append(ctx.salida.agregar_texto(
                linea, Punto(self._x0 + 0.05, y - self._fila * (i + 0.5)), self._h, self._estilo, self.CAPA, self.nombre,
                AlineacionTexto.IZQUIERDA_MEDIO))
        for i, linea in enumerate(der):
            self._ids.append(ctx.salida.agregar_texto(
                linea, Punto((corte + self._x0 + self._ancho) / 2, y - self._fila * (i + 0.5)), self._h, self._estilo,
                self.CAPA, self.nombre, AlineacionTexto.CENTRO_MEDIO))
        return y - alto

    def _nota(self, ctx, y: float, texto: str) -> float:
        lineas = self._lineas(texto, self._ancho - 0.1)
        alto = self._fila * len(lineas)
        self._caja(ctx, y, alto)
        for i, linea in enumerate(lineas):
            self._ids.append(ctx.salida.agregar_texto(
                linea, Punto(self._x0 + 0.05, y - self._fila * (i + 0.5)), self._h * 0.9, self._estilo, self.CAPA,
                self.nombre, AlineacionTexto.IZQUIERDA_MEDIO))
        return y - alto
