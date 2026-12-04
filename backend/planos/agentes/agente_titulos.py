from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.punto import Punto
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteTitulos(AgenteBase):
    """Título bajo cada planta con el mismo estilo de las entregas:
    "PLANTA  ESTRUCTURAL / N+x.xx / 1:50" y "PLANTA  DE CIMENTACIÓN / N-x.xx / 1:50"."""

    nombre = "titulos"
    descripcion = "Pone nombre, nivel y escala a cada planta"
    requiere = ()

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        plantas = ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION) + ctx.bloques_de(TipoBloque.PLANTA_PISO)
        if not plantas:
            return False
        cfg = ctx.configuracion.titulos
        self._preparar_capas(ctx, "TITULO")
        ctx.salida.asegurar_estilo_texto(ctx.configuracion.estilos_texto[cfg.estilo])
        escala = ctx.datos.escala
        for b in plantas:
            if b.tipo is TipoBloque.PLANTA_CIMENTACION:
                nivel = ctx.datos.extras.get("nivel_cimentacion", "").strip()
                lineas = ["PLANTA  DE CIMENTACIÓN"] + ([nivel] if nivel else []) + [escala]
                altura = cfg.altura_cimentacion
                if not nivel:
                    res.agregar(Severidad.AVISO, "No se indicó el nivel de cimentación: el título va sin nivel")
            else:
                lineas = ["PLANTA  ESTRUCTURAL", b.etiqueta, escala]
                altura = cfg.altura_planta
            texto = "{\\T%s;%s}" % (cfg.factor_espaciado, "\\P".join(lineas))
            pos = Punto(b.caja.centro.x, b.caja.ymin - cfg.separacion_debajo)
            b.ids.append(ctx.salida.agregar_mtexto(texto, pos, altura, cfg.estilo, "TITULO", self.nombre, AlineacionTexto.CENTRO_ARRIBA, fondo=True))
            b.caja = ctx.salida.caja_de(b.ids)
            res.agregar(Severidad.INFO, " / ".join(lineas))
        return True
