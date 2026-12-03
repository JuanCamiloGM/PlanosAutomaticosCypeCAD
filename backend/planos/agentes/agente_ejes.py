from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.eje import Eje
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.detector_ejes import DetectorEjes
from planos.core.servicios.emparejador_columnas import EmparejadorColumnas
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteEjes(AgenteBase):
    """Ejes por las columnas en todas las plantas, con el mismo nombre en todas.

    Se toma como referencia la planta de cimentación (tiene todas las columnas). Cada planta se
    ubica respecto a ella por sus columnas comunes; así el eje B es el mismo eje en todos los
    niveles. Nombres arriba, abajo, a la izquierda y a la derecha; cotas entre ejes.
    """

    nombre = "ejes"
    descripcion = "Coloca y acota los ejes de columnas en cada planta"
    requiere = ()

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        plantas = ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION) + ctx.bloques_de(TipoBloque.PLANTA_PISO)
        if not plantas:
            res.agregar(Severidad.AVISO, "No hay plantas para poner ejes")
            return False
        if ctx.numeracion_ejes is None:
            res.agregar(Severidad.AVISO, "No se indicó la numeración de los ejes (letras/números y sentido): no se dibujan")
            return False
        cfg = ctx.configuracion
        self._preparar_capas(ctx, "ejes", "C-COTAS", "EJES-TEXTO", cfg.capa_cotas)
        ctx.salida.asegurar_estilo_texto(cfg.estilos_texto[cfg.ejes.estilo_texto])
        estilo = cfg.estilos_cota[cfg.cota_ejes]
        ctx.salida.asegurar_estilo_texto(cfg.estilos_texto[estilo.estilo_texto])
        ctx.salida.asegurar_estilo_cota(estilo)
        emp = EmparejadorColumnas()
        columnas = {b.id: self._columnas(ctx, b, emp) for b in plantas}
        referencia = plantas[0]
        ref_cols = columnas[referencia.id]
        # Todas las columnas llevadas a las coordenadas de la referencia.
        globales: dict[str, Caja] = dict(ref_cols)
        desplaz: dict[str, tuple[float, float]] = {referencia.id: (0.0, 0.0)}
        for b in plantas[1:]:
            t, problemas, comunes = emp.traslacion_comun(ref_cols, columnas[b.id], 0.002)
            if t is None:
                res.agregar(Severidad.AVISO, f"{b.etiqueta}: no se pudo alinear con la referencia; sus ejes se calculan aparte",
                            "; ".join(problemas))
                continue
            desplaz[b.id] = t
            for n, c in columnas[b.id].items():
                globales.setdefault(n, c.desplazada(*t))
        detector = DetectorEjes(cfg.ejes)
        ejes_globales = detector.detectar(list(globales.values()), ctx.numeracion_ejes)
        res.agregar(Severidad.INFO, "Numeración: " + ctx.numeracion_ejes.descripcion())
        for b in plantas:
            if b.id in desplaz:
                dx, dy = desplaz[b.id]
                propios = self._ejes_con_columnas(ejes_globales, columnas[b.id], dx, dy, cfg.ejes.tolerancia_agrupacion)
            else:
                propios = detector.detectar(list(columnas[b.id].values()), ctx.numeracion_ejes)
            if not propios:
                res.agregar(Severidad.AVISO, f"{b.etiqueta}: no tiene columnas para definir ejes")
                continue
            self._dibujar(ctx, b, propios)
            ctx.ejes_por_bloque[b.id] = propios
            nombres = " ".join(e.nombre for e in propios)
            res.agregar(Severidad.INFO, f"{b.etiqueta}: ejes {nombres}")
        res.metricas["ejes"] = len(ejes_globales)
        return True

    @staticmethod
    def _columnas(ctx, b: Bloque, emp: EmparejadorColumnas) -> dict[str, Caja]:
        cype = ctx.configuracion.cype
        ents = ctx.salida.entidades(ids=b.ids)
        cols, _ = emp.emparejar(
            [e for e in ents if e.capa == cype.capa_columna], [e for e in ents if e.capa == cype.capa_nombre_columna]
        )
        return cols

    @staticmethod
    def _ejes_con_columnas(ejes: list[Eje], cols: dict[str, Caja], dx: float, dy: float, tol: float) -> list[Eje]:
        """Ejes globales que tienen al menos una columna en esta planta, en coordenadas de la planta."""
        propios = []
        for e in ejes:
            if e.orientacion is Orientacion.VERTICAL:
                n = sum(1 for c in cols.values() if abs(c.centro.x + dx - e.coordenada) <= max(tol, c.ancho / 2))
                coord = e.coordenada - dx
            else:
                n = sum(1 for c in cols.values() if abs(c.centro.y + dy - e.coordenada) <= max(tol, c.alto / 2))
                coord = e.coordenada - dy
            if n:
                propios.append(Eje(e.nombre, e.orientacion, coord, n))
        return propios

    def _dibujar(self, ctx, b: Bloque, ejes: list[Eje]) -> None:
        cfg = ctx.configuracion
        ce = cfg.ejes
        caja = b.caja
        r = ce.radio_burbuja
        verticales = sorted((e for e in ejes if e.orientacion is Orientacion.VERTICAL), key=lambda e: e.coordenada)
        # Cotas: entre ejes consecutivos en el espacio (sin importar el sentido de la numeración).
        horizontales = sorted((e for e in ejes if e.orientacion is Orientacion.HORIZONTAL), key=lambda e: e.coordenada)
        y0, y1 = caja.ymin - ce.prolongacion, caja.ymax + ce.prolongacion
        x0, x1 = caja.xmin - ce.prolongacion, caja.xmax + ce.prolongacion
        nuevos: list[str] = []
        sal = ctx.salida
        for e in verticales:
            nuevos.append(sal.agregar_linea(Punto(e.coordenada, y0), Punto(e.coordenada, y1), "ejes", self.nombre))
            for cy in (y1 + r, y0 - r):
                nuevos.append(sal.agregar_circulo(Punto(e.coordenada, cy), r, "C-COTAS", self.nombre))
                nuevos.append(sal.agregar_texto(e.nombre, Punto(e.coordenada, cy), ce.altura_texto, ce.estilo_texto,
                                                "EJES-TEXTO", self.nombre, AlineacionTexto.CENTRO_MEDIO))
        for e in horizontales:
            nuevos.append(sal.agregar_linea(Punto(x0, e.coordenada), Punto(x1, e.coordenada), "ejes", self.nombre))
            for cx in (x0 - r, x1 + r):
                nuevos.append(sal.agregar_circulo(Punto(cx, e.coordenada), r, "C-COTAS", self.nombre))
                nuevos.append(sal.agregar_texto(e.nombre, Punto(cx, e.coordenada), ce.altura_texto, ce.estilo_texto,
                                                "EJES-TEXTO", self.nombre, AlineacionTexto.CENTRO_MEDIO))
        s = ce.separacion_cota
        for a, c in zip(verticales, verticales[1:]):
            for y in (caja.ymax + s, caja.ymin - s):
                nuevos.append(sal.agregar_cota_lineal(Punto(a.coordenada, y), Punto(c.coordenada, y), Punto(a.coordenada, y),
                                                      0, cfg.cota_ejes, cfg.capa_cotas, self.nombre))
        for a, c in zip(horizontales, horizontales[1:]):
            for x in (caja.xmin - s, caja.xmax + s):
                nuevos.append(sal.agregar_cota_lineal(Punto(x, a.coordenada), Punto(x, c.coordenada), Punto(x, a.coordenada),
                                                      90, cfg.cota_ejes, cfg.capa_cotas, self.nombre))
        b.ids.extend(nuevos)
        b.caja = sal.caja_de(b.ids)
