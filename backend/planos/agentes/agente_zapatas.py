from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.emparejador_columnas import EmparejadorColumnas
from planos.core.servicios.extractor_segmentos import ExtractorSegmentos
from planos.core.servicios.reconstructor_zapatas import ReconstructorZapatas
from planos.core.tipos.forma_zapata import FormaZapata
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteZapatas(AgenteBase):
    """Completa el contorno de cada zapata (solo cuadrada o rectangular) y la achura con
    AR-CONC escala 0.003 en ACHURADO FUERTE, una por una.

    Las líneas de CYPE no se tocan: el contorno completo se dibuja como una polilínea cerrada
    nueva en la capa ZAPATAS, que también es el borde del achurado.
    """

    nombre = "zapatas"
    descripcion = "Completa el contorno de las zapatas y las achura"
    requiere = ('planta_cimentacion',)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        planta = next(iter(ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION)), None)
        if planta is None:
            res.agregar(Severidad.AVISO, "No hay planta de cimentación")
            return False
        cfg, cype = ctx.configuracion.zapatas, ctx.configuracion.cype
        ents = ctx.salida.entidades(ids=planta.ids)
        extractor = ExtractorSegmentos()
        contorno = extractor.extraer([e for e in ents if e.capa == cype.capa_contorno_zapata])
        if not contorno:
            res.agregar(Severidad.ERROR, "La planta de cimentación no trae contornos de zapata (ZAP_CONTORNO)")
            return True
        columnas, problemas = EmparejadorColumnas().emparejar(
            [e for e in ents if e.capa == cype.capa_columna], [e for e in ents if e.capa == cype.capa_nombre_columna]
        )
        for p in problemas:
            res.agregar(Severidad.AVISO, p)
        # Las caras de las vigas de CYPE (no se copian al plano) explican dónde está cortado el contorno.
        fuente_nombre = planta.marco_origen.split("#")[0]
        fuente = ctx.documentos_fuente[fuente_nombre]
        marco = next(m for f in ctx.fuentes for m in f.marcos if m.clave == planta.marco_origen)
        caras = extractor.extraer(
            [e for e in fuente.entidades(ids=marco.ids) if e.capa == "VIG_CARAS"], planta.transformacion
        )
        resultado = ReconstructorZapatas(cfg).reconstruir(contorno, columnas, caras)
        for error in resultado.errores:
            res.agregar(Severidad.ERROR, error)
        self._preparar_capas(ctx, "ZAPATAS", "ACHURADO FUERTE")
        for z in resultado.zapatas:
            c = z.caja
            rect = [Punto(c.xmin, c.ymin), Punto(c.xmax, c.ymin), Punto(c.xmax, c.ymax), Punto(c.xmin, c.ymax)]
            planta.ids.append(ctx.salida.agregar_polilinea(rect, "ZAPATAS", self.nombre, cerrada=True))
            planta.ids.append(
                ctx.salida.agregar_achurado(rect, cfg.patron_achurado, cfg.escala_achurado, "ACHURADO FUERTE", self.nombre)
            )
        ctx.zapatas = resultado.zapatas
        res.metricas["zapatas"] = len(resultado.zapatas)
        res.metricas["cuadradas"] = sum(1 for z in resultado.zapatas if z.forma is FormaZapata.CUADRADA)
        res.metricas["rectangulares"] = sum(1 for z in resultado.zapatas if z.forma is FormaZapata.RECTANGULAR)
        detalle = "; ".join(f"{z.etiqueta}: {z.caja.ancho:.2f} x {z.caja.alto:.2f} ({z.forma.value})" for z in resultado.zapatas)
        res.agregar(Severidad.INFO, f"{len(resultado.zapatas)} zapatas completadas y achuradas", detalle)
        return True
