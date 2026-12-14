from __future__ import annotations

from planos.core.contratos.i_geometria_paneles import IGeometriaPaneles
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.modelos.segmento import Segmento
from planos.core.servicios.extractor_segmentos import ExtractorSegmentos
from planos.core.servicios.ordenador_panos import OrdenadorPanos
from planos.core.tipos.tipo_entidad import TipoEntidad


class VistaPlanta:
    """Lo que las reglas necesitan leer de una planta ya dibujada: caras de vigas, columnas,
    paños numerados (igual que en el análisis), viguetas, nombres y cotas."""

    CAPA_VIGAS = "VIG_CARAS"
    CAPA_VIGUETAS = "VIGUETAS"
    CAPA_NOMBRES_VIGUETA = "VIGUETAS-TEXTO"

    def __init__(self, ctx: ContextoEjecucion, bloque: Bloque, geometria: IGeometriaPaneles) -> None:
        self.bloque = bloque
        self.entidades: list[EntidadDibujo] = ctx.salida.entidades(ids=bloque.ids)
        cype = ctx.configuracion.cype
        self.caras: list[Segmento] = ExtractorSegmentos().extraer([e for e in self.entidades if e.capa == self.CAPA_VIGAS])
        self.columnas = [
            e for e in self.entidades
            if e.capa == cype.capa_columna and e.tipo in (TipoEntidad.POLILINEA, TipoEntidad.CIRCULO) and e.caja
        ]
        self.placa = ctx.placas.get(bloque.etiqueta)
        self._geo = geometria
        self._panos: list[list[Punto]] | None = None

    @property
    def panos(self) -> list[list[Punto]]:
        if self._panos is None:
            minimo = max(0.6, self.placa.separacion_ejes) if self.placa else 0.6
            crudos = self._geo.panos(self.caras, [c.caja for c in self.columnas], [], minimo)
            self._panos = OrdenadorPanos().ordenar(crudos, self.bloque.transformacion.inversa().aplicar)
        return self._panos

    def lineas(self, capa: str) -> list[EntidadDibujo]:
        return [e for e in self.entidades if e.capa == capa and e.tipo is TipoEntidad.LINEA and len(e.puntos) == 2]

    def textos(self, capa: str | None = None) -> list[EntidadDibujo]:
        return [e for e in self.entidades if e.tipo.es_texto and (capa is None or e.capa == capa)]

    @staticmethod
    def medio(e: EntidadDibujo) -> Punto:
        a, b = e.puntos[0], e.puntos[-1]
        return Punto((a.x + b.x) / 2, (a.y + b.y) / 2)

    @staticmethod
    def es_vertical(e: EntidadDibujo) -> bool:
        a, b = e.puntos[0], e.puntos[-1]
        return abs(a.x - b.x) < 1e-6
