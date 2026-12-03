from __future__ import annotations

import os
from collections import Counter

from planos.core.contratos.i_agente import IAgente
from planos.core.contratos.i_explorador_proyecto import IExploradorProyecto
from planos.core.contratos.i_fabrica_documentos import IFabricaDocumentos
from planos.core.modelos.analisis_proyecto import AnalisisProyecto
from planos.core.modelos.configuracion import Configuracion
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.datos_proyecto import DatosProyecto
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
    ) -> None:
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
        return analisis, ctx
