from __future__ import annotations

import os
from typing import TextIO
from datetime import datetime

from planos.agentes.agente_achurado_columnas import AgenteAchuradoColumnas
from planos.agentes.agente_alineador_vigas import AgenteAlineadorVigas
from planos.agentes.agente_compaginador import AgenteCompaginador
from planos.agentes.agente_cotas_cimentacion import AgenteCotasCimentacion
from planos.agentes.agente_cuadro_especificaciones import AgenteCuadroEspecificaciones
from planos.agentes.agente_despiece_columnas import AgenteDespieceColumnas
from planos.agentes.agente_despiece_escaleras import AgenteDespieceEscaleras
from planos.agentes.agente_despiece_vcim import AgenteDespieceVcim
from planos.agentes.agente_despiece_zapatas import AgenteDespieceZapatas
from planos.agentes.agente_diagramador_vigas import AgenteDiagramadorVigas
from planos.agentes.agente_ejes import AgenteEjes
from planos.agentes.agente_inventario import AgenteInventario
from planos.agentes.agente_memoria import AgenteMemoria
from planos.agentes.agente_placa_aligerada import AgentePlacaAligerada
from planos.agentes.agente_planta_cimentacion import AgentePlantaCimentacion
from planos.agentes.agente_plantas import AgentePlantas
from planos.agentes.agente_revisor_maestro import AgenteRevisorMaestro
from planos.agentes.agente_rotulos import AgenteRotulos
from planos.agentes.agente_titulos import AgenteTitulos
from planos.agentes.agente_vigas_cimentacion import AgenteVigasCimentacion
from planos.agentes.agente_zapatas import AgenteZapatas
from planos.casos_uso.analizar_proyecto import AnalizarProyecto
from planos.casos_uso.generar_planos import GenerarPlanos
from planos.casos_uso.renderizar_hojas import RenderizarHojas
from planos.composicion.ajustes_locales import AjustesLocales
from planos.composicion.cargador_env import CargadorEnv
from planos.composicion.detector_credenciales_claude import DetectorCredencialesClaude
from planos.core.contratos.i_analista_proyecto import IAnalistaProyecto
from planos.core.modelos.decision import Decision
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.aplicador_decisiones import AplicadorDecisiones
from planos.core.servicios.detector_hojas import DetectorHojas
from planos.core.servicios.inspector_reglas import InspectorReglas
from planos.core.servicios.reglas.regla_achurado_columnas import ReglaAchuradoColumnas
from planos.core.servicios.reglas.regla_achurado_zapatas import ReglaAchuradoZapatas
from planos.core.servicios.reglas.regla_achurados_por_capa import ReglaAchuradosPorCapa
from planos.core.servicios.reglas.regla_bloques_sin_solape import ReglaBloquesSinSolape
from planos.core.servicios.reglas.regla_capas_plantilla import ReglaCapasPlantilla
from planos.core.servicios.reglas.regla_capas_por_agente import ReglaCapasPorAgente
from planos.core.servicios.reglas.regla_codigo_rotulo import ReglaCodigoRotulo
from planos.core.servicios.reglas.regla_contorno_zapatas import ReglaContornoZapatas
from planos.core.servicios.reglas.regla_cotas_despiece_zapata import ReglaCotasDespieceZapata
from planos.core.servicios.reglas.regla_cotas_ejes import ReglaCotasEjes
from planos.core.servicios.reglas.regla_cotas_viguetas import ReglaCotasViguetas
from planos.core.servicios.reglas.regla_cotas_zapatas import ReglaCotasZapatas
from planos.core.servicios.reglas.regla_cuadro_memoria import ReglaCuadroMemoria
from planos.core.servicios.reglas.regla_dentro_del_area import ReglaDentroDelArea
from planos.core.servicios.reglas.regla_doble_firma import ReglaDobleFirma
from planos.core.servicios.reglas.regla_eje_por_columna import ReglaEjePorColumna
from planos.core.servicios.reglas.regla_filas_alineadas import ReglaFilasAlineadas
from planos.core.servicios.reglas.regla_integridad import ReglaIntegridad
from planos.core.servicios.reglas.regla_nombre_vigueta import ReglaNombreVigueta
from planos.core.servicios.reglas.regla_nombres_ejes import ReglaNombresEjes
from planos.core.servicios.reglas.regla_numeracion_ejes import ReglaNumeracionEjes
from planos.core.servicios.reglas.regla_numeracion_hojas import ReglaNumeracionHojas
from planos.core.servicios.reglas.regla_orden_hojas import ReglaOrdenHojas
from planos.core.servicios.reglas.regla_orden_porticos import ReglaOrdenPorticos
from planos.core.servicios.reglas.regla_panos_vacios import ReglaPanosVacios
from planos.core.servicios.reglas.regla_prima_ejes import ReglaPrimaEjes
from planos.core.servicios.reglas.regla_riostras import ReglaRiostras
from planos.core.servicios.reglas.regla_salida_fuera_del_proyecto import ReglaSalidaFueraDelProyecto
from planos.core.servicios.reglas.regla_separacion_viguetas import ReglaSeparacionViguetas
from planos.core.servicios.reglas.regla_sin_capas_vacias import ReglaSinCapasVacias
from planos.core.servicios.reglas.regla_sin_vigas_metalicas import ReglaSinVigasMetalicas
from planos.core.servicios.reglas.regla_textos_sin_montar import ReglaTextosSinMontar
from planos.core.servicios.reglas.regla_titulo_planta import ReglaTituloPlanta
from planos.core.servicios.reglas.regla_columnas_alineadas import ReglaColumnasAlineadas
from planos.core.servicios.reglas.regla_columnas_completas import ReglaColumnasCompletas
from planos.core.servicios.reglas.regla_columnas_con_despiece import ReglaColumnasConDespiece
from planos.core.servicios.reglas.regla_escaleras_completas import ReglaEscalerasCompletas
from planos.core.servicios.reglas.regla_contenido_sin_usar import ReglaContenidoSinUsar
from planos.core.servicios.reglas.regla_despieces_completos import ReglaDespiecesCompletos
from planos.core.servicios.reglas.regla_hojas_de_vigas_llenas import ReglaHojasDeVigasLlenas
from planos.core.servicios.reglas.regla_secciones_enteras import ReglaSeccionesEnteras
from planos.core.servicios.reglas.regla_viguetas_fuera_de_vigas import ReglaViguetasFueraDeVigas
from planos.core.tipos.estado_agente import EstadoAgente
from planos.core.tipos.severidad import Severidad
from planos.infraestructura.analista.analista_claude import AnalistaClaude
from planos.infraestructura.analista.analista_expediente_en_disco import AnalistaExpedienteEnDisco
from planos.infraestructura.analista.analista_reglas import AnalistaReglas
from planos.infraestructura.geometria.renderizador_marcos_matplotlib import RenderizadorMarcosMatplotlib
from planos.core.contratos.i_agente import IAgente
from planos.core.contratos.i_conversor_dwg import IConversorDwg
from planos.core.contratos.i_notificador import INotificador
from planos.core.contratos.i_registro_progreso import IRegistroProgreso
from planos.core.modelos.configuracion import Configuracion
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.parametros_placa import ParametrosPlaca
from planos.infraestructura.archivos.explorador_proyecto_fs import ExploradorProyectoFs
from planos.infraestructura.autocad.conversor_accoreconsole import ConversorAccoreconsole
from planos.infraestructura.configuracion.repositorio_configuracion_yaml import RepositorioConfiguracionYaml
from planos.infraestructura.dibujo.fabrica_documentos_ezdxf import FabricaDocumentosEzdxf
from planos.infraestructura.geometria.geometria_paneles_shapely import GeometriaPanelesShapely
from planos.infraestructura.memoria.lector_memoria_pdf import LectorMemoriaPdf
from planos.infraestructura.progreso.notificador_consola import NotificadorConsola
from planos.infraestructura.progreso.notificador_memoria import NotificadorMemoria
from planos.infraestructura.reporte.escritor_reporte_compuesto import EscritorReporteCompuesto
from planos.infraestructura.reporte.escritor_reporte_html import EscritorReporteHtml
from planos.infraestructura.reporte.escritor_reporte_json import EscritorReporteJson


class Contenedor:
    """Arma el grafo de objetos. El orden de los agentes es el orden del proceso del usuario."""

    def __init__(self, raiz_repo: str) -> None:
        self.raiz = raiz_repo
        CargadorEnv().cargar(os.path.join(raiz_repo, ".env"))
        self.ajustes = AjustesLocales.cargar(os.path.join(raiz_repo, "config", "local.yaml"))
        self.configuracion: Configuracion = RepositorioConfiguracionYaml(
            os.path.join(raiz_repo, "config", "catalogos")
        ).cargar()
        self.fabrica = FabricaDocumentosEzdxf()
        self.explorador = ExploradorProyectoFs()
        self.conversor: IConversorDwg | None = (
            ConversorAccoreconsole(self.ajustes.accoreconsole) if os.path.isfile(self.ajustes.accoreconsole) else None
        )

    def agentes(self) -> list[IAgente]:
        return [
            AgenteInventario(self._exigir_autocad(), self.fabrica),
            AgenteMemoria(LectorMemoriaPdf()),
            AgentePlantaCimentacion(),
            AgenteVigasCimentacion(),
            AgenteZapatas(),
            AgenteCotasCimentacion(),
            AgentePlantas(),
            AgentePlacaAligerada(GeometriaPanelesShapely()),
            AgenteAchuradoColumnas(),
            AgenteEjes(),
            AgenteTitulos(),
            AgenteDespieceZapatas(),
            AgenteDespieceVcim(),
            AgenteDespieceColumnas(),
            AgenteDespieceEscaleras(),
            AgenteDiagramadorVigas(),
            AgenteCuadroEspecificaciones(),
            AgenteCompaginador(),
            AgenteAlineadorVigas(),
            AgenteRotulos(),
            AgenteRevisorMaestro(),
        ]

    def analista(self) -> IAnalistaProyecto:
        """Con credenciales de Claude, el analista con IA; sin ellas, el de reglas (y lo dice)."""
        if self.ia_disponible:
            return AnalistaClaude()
        return AnalistaReglas(
            "Este PC no tiene acceso a la API de Claude (ni clave en .env ni 'ant auth login'): análisis solo por reglas"
        )

    @property
    def ia_disponible(self) -> bool:
        return DetectorCredencialesClaude().describir() is not None

    def analista_orquestado(self, carpeta_imagenes: str) -> IAnalistaProyecto:
        """Cuando quien analiza es Claude Code: reglas + imágenes de las plantas en disco
        (Claude las mira; no se gasta una segunda llamada a la API)."""
        return AnalistaExpedienteEnDisco(
            AnalistaReglas("Recomendaciones por reglas; el orquestador (Claude Code) las revisa con las imágenes"),
            carpeta_imagenes,
        )

    def analizar(self, analista: IAnalistaProyecto | None = None) -> AnalizarProyecto:
        return AnalizarProyecto(
            self.explorador,
            self.fabrica,
            AgenteInventario(self._exigir_autocad(), self.fabrica),
            self.configuracion,
            self.ajustes.carpeta_cache,
            analista or self.analista(),
            RenderizadorMarcosMatplotlib(),
            GeometriaPanelesShapely(),
        )

    def renderizar(self) -> RenderizarHojas:
        hoja = self.configuracion.hoja
        return RenderizarHojas(
            self.conversor,
            self.fabrica,
            RenderizadorMarcosMatplotlib(),
            DetectorHojas(hoja.ancho_papel / hoja.alto_papel),
            self.ajustes.carpeta_cache,
        )

    def registro_progreso(self) -> IRegistroProgreso:
        return NotificadorMemoria()

    def notificador_consola(self, destino: TextIO | None = None) -> INotificador:
        return NotificadorConsola(destino)

    def _exigir_autocad(self) -> IConversorDwg:
        if self.conversor is None:
            raise RuntimeError(f"No se encontró AutoCAD (accoreconsole) en {self.ajustes.accoreconsole}")
        return self.conversor

    def inspector(self) -> InspectorReglas:
        """Una verificación por regla automática del catálogo (config/catalogos/reglas.yaml)."""
        geo = GeometriaPanelesShapely()
        verificaciones = [
            ReglaAchuradoColumnas(),
            ReglaAchuradoZapatas(),
            ReglaAchuradosPorCapa(),
            ReglaBloquesSinSolape(),
            ReglaCapasPlantilla(),
            ReglaCapasPorAgente(),
            ReglaCodigoRotulo(),
            ReglaContornoZapatas(),
            ReglaCotasEjes(),
            ReglaCotasViguetas(geo),
            ReglaCotasZapatas(),
            ReglaCuadroMemoria(),
            ReglaDentroDelArea(),
            ReglaDobleFirma(),
            ReglaEjePorColumna(),
            ReglaFilasAlineadas(),
            ReglaIntegridad(),
            ReglaNombreVigueta(geo),
            ReglaNombresEjes(),
            ReglaNumeracionEjes(),
            ReglaNumeracionHojas(),
            ReglaOrdenHojas(),
            ReglaOrdenPorticos(),
            ReglaPanosVacios(geo),
            ReglaPrimaEjes(),
            ReglaRiostras(geo),
            ReglaSalidaFueraDelProyecto(self.ajustes.subcarpeta_salida),
            ReglaSeparacionViguetas(geo),
            ReglaSinCapasVacias(),
            ReglaSinVigasMetalicas(),
            ReglaTextosSinMontar(),
            ReglaTituloPlanta(),
            ReglaContenidoSinUsar(),
            ReglaCotasDespieceZapata(),
            ReglaDespiecesCompletos(),
            ReglaColumnasConDespiece(),
            ReglaColumnasCompletas(),
            ReglaColumnasAlineadas(),
            ReglaEscalerasCompletas(),
            ReglaHojasDeVigasLlenas(),
            ReglaSeccionesEnteras(),
            ReglaViguetasFueraDeVigas(geo),
        ]
        return InspectorReglas(self.configuracion.reglas, verificaciones)

    def generar(self, notificador: INotificador) -> GenerarPlanos:
        escritor = EscritorReporteCompuesto([EscritorReporteJson(), EscritorReporteHtml()])
        return GenerarPlanos(self.agentes()[1:], self.fabrica, self.conversor, escritor, notificador, self.inspector())

    def contexto(
        self,
        ctx_analisis: ContextoEjecucion,
        datos: DatosProyecto,
        placas: dict[str, ParametrosPlaca],
        decisiones: list[Decision] | None = None,
        respuestas: dict[str, str] | None = None,
        resumen_analista: str = "",
        carpeta_salida: str = "",
    ) -> ContextoEjecucion:
        """Contexto de generación que reutiliza el inventario ya hecho en el análisis y aplica
        las decisiones que confirmó el usuario. `carpeta_salida` vacía = <proyecto>/PLANOS-IA/<fecha>."""
        fuentes, registro, problemas = AplicadorDecisiones().aplicar(
            list(ctx_analisis.fuentes), decisiones or [], respuestas or {}
        )
        resultado = ResultadoAgente("analista", "Analiza el proyecto y propone las decisiones de criterio", EstadoAgente.OK)
        if resumen_analista:
            resultado.agregar(Severidad.INFO, resumen_analista)
        for r in registro:
            resultado.agregar(Severidad.INFO, r)
        for p in problemas:
            resultado.agregar(Severidad.AVISO, p)
        resultado.metricas["decisiones"] = len(decisiones or [])
        resultado.estado = resultado.estado_final()
        sello = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        salida = carpeta_salida or os.path.join(ctx_analisis.proyecto.carpeta, self.ajustes.subcarpeta_salida, sello)
        return ContextoEjecucion(
            proyecto=ctx_analisis.proyecto,
            datos=datos,
            configuracion=self.configuracion,
            carpeta_trabajo=ctx_analisis.carpeta_trabajo,
            carpeta_salida=salida,
            salida=self.fabrica.nuevo("salida"),
            placas=placas,
            fuentes=fuentes,
            documentos_fuente=dict(ctx_analisis.documentos_fuente),
            resultados=list(ctx_analisis.resultados) + [resultado],
        )
