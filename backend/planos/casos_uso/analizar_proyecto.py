from __future__ import annotations

import os
from collections import Counter

from planos.core.contratos.i_agente import IAgente
from planos.core.contratos.i_analista_proyecto import IAnalistaProyecto
from planos.core.contratos.i_renderizador_marcos import IRenderizadorMarcos
from planos.core.contratos.i_explorador_proyecto import IExploradorProyecto
from planos.core.contratos.i_fabrica_documentos import IFabricaDocumentos
from planos.core.modelos.analisis_proyecto import AnalisisProyecto
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.configuracion import Configuracion
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.expediente_proyecto import ExpedienteProyecto
from planos.core.servicios.detector_decisiones import DetectorDecisiones
from planos.core.servicios.lector_tabla_losa import LectorTablaLosa
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.tipos.tipo_marco import TipoMarco


class AnalizarProyecto:
    """Explora la carpeta, convierte copias de los DWG (con caché) y devuelve los niveles y los
    datos de losa de CYPE para que el usuario confirme la placa aligerada. No genera nada."""

    def __init__(
        self,
        explorador: IExploradorProyecto,
        fabrica: IFabricaDocumentos,
        inventario: IAgente,
        configuracion: Configuracion,
        carpeta_cache: str,
        analista: IAnalistaProyecto,
        renderizador: IRenderizadorMarcos | None = None,
    ) -> None:
        self._analista = analista
        self._renderizador = renderizador
        self._explorador = explorador
        self._fabrica = fabrica
        self._inventario = inventario
        self._config = configuracion
        self._cache = carpeta_cache

    def carpeta_trabajo(self, codigo: str, carpeta: str) -> str:
        nombre = codigo or os.path.basename(os.path.normpath(carpeta))
        return os.path.join(self._cache, nombre)

    def ejecutar(self, carpeta: str) -> tuple[AnalisisProyecto, ContextoEjecucion]:
        proyecto = self._explorador.explorar(carpeta)
        ctx = ContextoEjecucion(
            proyecto=proyecto,
            datos=DatosProyecto(proyecto.codigo, (), ""),
            configuracion=self._config,
            carpeta_trabajo=self.carpeta_trabajo(proyecto.codigo, carpeta),
            carpeta_salida="",
            salida=self._fabrica.nuevo("analisis"),
        )
        resultado = self._inventario.ejecutar(ctx)
        ctx.resultados.append(resultado)  # el inventario también va al reporte de la generación
        analisis = AnalisisProyecto(proyecto, avisos=list(proyecto.avisos))
        analisis.avisos += [h.mensaje for h in resultado.hallazgos if h.severidad.peso >= 1]
        for f in ctx.fuentes:
            analisis.fuentes.append({"nombre": f.nombre, "marcos": dict(Counter(m.tipo.value for m in f.marcos))})
        marcos, _ = SelectorFuentes().elegir_por_nombre(ctx.fuentes, TipoMarco.PLANTA_PISO)
        lector = LectorTablaLosa()
        for m in marcos:
            nivel = m.titulo or m.clave
            if nivel not in analisis.niveles:
                analisis.niveles.append(nivel)
            if nivel in analisis.losas:
                continue
            doc = ctx.documentos_fuente[m.fuente]
            textos = [e.texto_plano for e in doc.entidades(ids=m.ids) if e.tipo.es_texto and e.capa.startswith("TAB_")]
            losa = lector.leer(nivel, textos)
            if losa is not None:
                analisis.losas[nivel] = losa
        if not analisis.niveles:
            analisis.avisos.append(
                "No hay plantas estructurales de CYPE en este proyecto (¿falta exportar EST.DWG?): "
                "solo se armará lo de cimentación. Los N+x.dwg sin marcos de CYPE son fondos de arquitectura."
            )
        analisis.dictamen = self._analista.analizar(self._expediente(analisis, ctx, marcos))
        return analisis, ctx

    MAX_IMAGENES = 8
    ANCHO_IMAGEN = 1400

    def _expediente(self, analisis: AnalisisProyecto, ctx: ContextoEjecucion, plantas) -> ExpedienteProyecto:
        decisiones = DetectorDecisiones().detectar(ctx.fuentes, ctx.documentos_fuente)
        niveles = [
            {
                "nivel": n,
                "losa_cype": None if n not in analisis.losas else {
                    "intereje_m": analisis.losas[n].intereje,
                    "ancho_nervio_m": analisis.losas[n].ancho_nervio,
                    "altura_total_m": analisis.losas[n].altura_total,
                },
            }
            for n in analisis.niveles
        ]
        expediente = ExpedienteProyecto(analisis.proyecto.codigo, analisis.fuentes, niveles, analisis.avisos, decisiones)
        if self._renderizador is None or not self._analista.necesita_imagenes:
            return expediente
        claves = [c for d in decisiones for c in d.evidencia] + [m.clave for m in plantas]
        por_clave = {m.clave: m for f in ctx.fuentes for m in f.marcos}
        elegidos = list(dict.fromkeys(c for c in claves if c in por_clave))[: self.MAX_IMAGENES]
        por_fuente: dict[str, list] = {}
        for clave in elegidos:
            por_fuente.setdefault(por_clave[clave].fuente, []).append(por_clave[clave])
        for fuente, marcos in por_fuente.items():  # cada DWG se dibuja una sola vez
            try:
                pngs = self._renderizador.pngs(ctx.documentos_fuente[fuente], [m.caja for m in marcos], self.ANCHO_IMAGEN)
            except Exception:  # noqa: BLE001 - una imagen que falla no detiene el análisis
                continue
            for m, png in zip(marcos, pngs):
                expediente.imagenes.append((f"marco {m.clave} ({m.tipo.value}, título '{m.titulo}')", png))
        return expediente
