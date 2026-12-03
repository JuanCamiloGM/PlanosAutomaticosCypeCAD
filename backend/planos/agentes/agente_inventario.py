from __future__ import annotations

import os
from collections import Counter

from planos.agentes.agente_base import AgenteBase
from planos.core.contratos.i_conversor_dwg import IConversorDwg
from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.contratos.i_fabrica_documentos import IFabricaDocumentos
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.agrupador_proximidad import AgrupadorProximidad
from planos.core.servicios.clasificador_marcos import ClasificadorMarcos
from planos.core.servicios.medidor_escala import MedidorEscala
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_entidad import TipoEntidad
from planos.core.tipos.tipo_marco import TipoMarco


class AgenteInventario(AgenteBase):
    """Copia y convierte cada DWG de CYPE a DXF (sin tocar el original), detecta sus marcos
    y clasifica qué contiene cada uno."""

    nombre = "inventario"
    descripcion = "Convierte copias de los DWG de CYPE y clasifica su contenido"

    PREFIJOS_CYPE = ("CIM_", "ZAP_", "ALZ_", "VIG_", "PILCP", "ESC_", "COLUMNA_DE_HORMIGON", "ARM_")
    TOLERANCIA_SIN_MARCO = 1.5
    MINIMO_ENTIDADES = 15

    def __init__(self, conversor: IConversorDwg, fabrica: IFabricaDocumentos) -> None:
        self._conversor = conversor
        self._fabrica = fabrica
        self._clasificador = ClasificadorMarcos()

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        if not ctx.proyecto.dwgs:
            res.agregar(Severidad.ERROR, "No hay DWG de CYPE en la carpeta de modelo")
            return False
        os.makedirs(ctx.carpeta_trabajo, exist_ok=True)
        for ruta in ctx.proyecto.dwgs:
            nombre = os.path.splitext(os.path.basename(ruta))[0]
            dxf = os.path.join(ctx.carpeta_trabajo, f"{nombre}.dxf")
            fecha = os.path.getmtime(ruta)
            if not (os.path.isfile(dxf) and os.path.getmtime(dxf) >= fecha):
                self._conversor.dwg_a_dxf(ruta, dxf)
            doc = self._fabrica.abrir(dxf, nombre)
            marcos = self._marcos(doc, nombre, ctx.configuracion.cype.capa_marco)
            if not marcos:
                res.agregar(Severidad.INFO, f"'{nombre}' no tiene marcos de CYPE (fondo o importación): no se usa")
                continue
            ctx.documentos_fuente[nombre] = doc
            ctx.fuentes.append(FuenteCype(nombre, ruta, dxf, fecha, tuple(marcos)))
            for m in marcos:
                factor = MedidorEscala().factor(doc.entidades(ids=m.ids))
                if factor is not None and abs(factor - 1.0) > 0.03:
                    res.agregar(
                        Severidad.ERROR,
                        f"'{m.clave}' ({m.tipo.value}) está dibujado a otra escala: las cotas valen {factor:.2f} veces lo que miden",
                        "Reexporte desde CYPE a escala 1:50; no se escala el dibujo de CYPE (integridad)",
                    )
            resumen = Counter(m.tipo.value for m in marcos)
            res.agregar(Severidad.INFO, f"'{nombre}': {len(marcos)} marcos", ", ".join(f"{k}: {v}" for k, v in resumen.items()))
        res.metricas["fuentes"] = len(ctx.fuentes)
        res.metricas["marcos"] = sum(len(f.marcos) for f in ctx.fuentes)
        tipos = {m.tipo for f in ctx.fuentes for m in f.marcos}
        for requerido in (TipoMarco.PLANTA_CIMENTACION, TipoMarco.DESPIECE_VCIM, TipoMarco.PLANTA_VCIM):
            if requerido not in tipos:
                res.agregar(Severidad.AVISO, f"Falta en los DWG de CYPE: {requerido.value}")
        return True

    def _marcos(self, doc: IDocumentoDibujo, nombre: str, capa_marco: str) -> list[Marco]:
        limites = [
            e.caja
            for e in doc.entidades(capas=[capa_marco])
            if e.tipo is TipoEntidad.POLILINEA and e.caja is not None
        ]
        limites.sort(key=lambda c: (-c.ymax, c.xmin))
        if not limites:
            limites = self._marcos_virtuales(doc)
            if not limites:
                return []
        asignadas: list[list] = [[] for _ in limites]
        for e in doc.entidades():
            if e.caja is None:
                continue
            centro = e.caja.centro
            for i, c in enumerate(limites):
                if c.contiene_punto(centro):
                    asignadas[i].append(e)
                    break
        marcos = []
        for i, (caja, ents) in enumerate(zip(limites, asignadas)):
            capas = Counter(e.capa for e in ents)
            textos = [e.texto or "" for e in ents if e.tipo.es_texto]
            tipo, nombres = self._clasificador.clasificar(capas, textos)
            tipo = self._clasificador.por_nombre_archivo(nombre, tipo)
            marcos.append(Marco(nombre, i, caja, tipo, self._titulo(ents), tuple(e.id for e in ents), nombres))
        return marcos

    def _marcos_virtuales(self, doc: IDocumentoDibujo) -> list[Caja]:
        """DWG exportado sin recuadro de hoja: si trae capas de CYPE, cada dibujo separado del
        resto (más de 1.5 m) se trata como un marco. Grupos muy pequeños se unen al más cercano."""
        ents = [e for e in doc.entidades() if e.caja is not None]
        if not any(e.capa.startswith(self.PREFIJOS_CYPE) for e in ents):
            return []
        grupos = AgrupadorProximidad().agrupar([e.caja for e in ents], self.TOLERANCIA_SIN_MARCO)
        grandes = [g for g in grupos if len(g) >= self.MINIMO_ENTIDADES]
        if not grandes:
            return []
        cajas = [Caja.union([ents[i].caja for i in g]) for g in grandes]
        for g in grupos:
            if len(g) >= self.MINIMO_ENTIDADES:
                continue
            c = Caja.union([ents[i].caja for i in g])
            k = min(range(len(cajas)), key=lambda j: cajas[j].centro.distancia(c.centro))
            cajas[k] = Caja.union([cajas[k], c])
        cajas = [c.ampliada(0.01) for c in cajas]
        cajas.sort(key=lambda c: (-c.ymax, c.xmin))
        return cajas

    @staticmethod
    def _titulo(ents) -> str:
        tablas = [e for e in ents if e.capa == "TABLAS" and e.tipo.es_texto and e.puntos]
        if not tablas:
            return ""
        primero = max(tablas, key=lambda e: (e.puntos[0].y, -e.puntos[0].x))
        return (primero.texto or "").strip()
