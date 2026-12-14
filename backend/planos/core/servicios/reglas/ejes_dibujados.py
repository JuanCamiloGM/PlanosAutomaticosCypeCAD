from __future__ import annotations

from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.eje_leido import EjeLeido
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class EjesDibujados:
    """Lee del dibujo (no del agente) los ejes de cada planta: líneas en 'ejes', burbujas en
    C-COTAS y nombres en EJES-TEXTO."""

    CAPA_EJES, CAPA_BURBUJAS, CAPA_NOMBRES = "ejes", "C-COTAS", "EJES-TEXTO"

    def plantas(self, ctx: ContextoEjecucion) -> list[Bloque]:
        bloques = ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION, TipoBloque.PLANTA_PISO)
        return [b for b in bloques if ctx.salida.entidades(ids=b.ids, capas=[self.CAPA_EJES])]

    def leer(self, ctx: ContextoEjecucion, b: Bloque) -> tuple[list[EjeLeido], list[EntidadDibujo]]:
        ents = ctx.salida.entidades(ids=b.ids)
        circulos = [e for e in ents if e.capa == self.CAPA_BURBUJAS and e.tipo is TipoEntidad.CIRCULO]
        textos = [e for e in ents if e.capa == self.CAPA_NOMBRES and e.tipo.es_texto]
        ejes: list[EjeLeido] = []
        for linea in (e for e in ents if e.capa == self.CAPA_EJES and e.tipo is TipoEntidad.LINEA):
            a, c = linea.puntos[0], linea.puntos[-1]
            vertical = abs(a.x - c.x) < 1e-6
            coord = a.x if vertical else a.y
            eje = EjeLeido(Orientacion.VERTICAL if vertical else Orientacion.HORIZONTAL, coord)
            for circ in circulos:
                centro = circ.puntos[0]
                if abs((centro.x if vertical else centro.y) - coord) > 1e-3:
                    continue
                nombre = next((t.texto_plano.strip() for t in textos if t.puntos[0].distancia(centro) <= (circ.radio or 0.25)), "")
                eje.nombres.append(nombre)
            ejes.append(eje)
        return ejes, ents
