from __future__ import annotations

import os
import time
from datetime import datetime

from planos.casos_uso.coordinador_maestro import CoordinadorMaestro
from planos.core.contratos.i_agente import IAgente
from planos.core.contratos.i_conversor_dwg import IConversorDwg
from planos.core.contratos.i_escritor_reporte import IEscritorReporte
from planos.core.contratos.i_fabrica_documentos import IFabricaDocumentos
from planos.core.contratos.i_notificador import INotificador
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.evento_progreso import EventoProgreso
from planos.core.modelos.reporte_final import ReporteFinal
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.comparador_firmas import ComparadorFirmas
from planos.core.tipos.estado_agente import EstadoAgente
from planos.core.tipos.severidad import Severidad


class GenerarPlanos:
    """Corre los agentes en orden, guarda el dibujo, verifica lo que AutoCAD guardó y escribe
    el reporte. Nunca se detiene por un agente: lo que falla queda en el reporte."""

    NOMBRE_GUARDADO = "guardado"

    def __init__(
        self,
        agentes: list[IAgente],
        fabrica: IFabricaDocumentos,
        conversor: IConversorDwg | None,
        escritor: IEscritorReporte,
        notificador: INotificador,
    ) -> None:
        self._agentes = agentes
        self._fabrica = fabrica
        self._conversor = conversor
        self._escritor = escritor
        self._notificador = notificador

    def ejecutar(self, ctx: ContextoEjecucion) -> ReporteFinal:
        reporte = ReporteFinal(ctx.proyecto.codigo, ctx.proyecto.carpeta, datetime.now().isoformat(timespec="seconds"))
        total = len(self._agentes) + 1
        coordinacion = CoordinadorMaestro(self._notificador).ejecutar(self._agentes, ctx, total)
        ctx.resultados.append(coordinacion)
        guardado = self._guardar(ctx)
        ctx.resultados.append(guardado)
        self._notificador.publicar(EventoProgreso(self.NOMBRE_GUARDADO, guardado.estado, "Archivos escritos", total, total))
        reporte.resultados = list(ctx.resultados)
        reporte.archivos = [str(v) for k, v in sorted(guardado.metricas.items()) if k.startswith("archivo")]
        reporte.hojas = [
            {"nombre": h.nombre, "contenido": h.contenido, "doble_firma": h.requiere_doble_firma} for h in ctx.hojas
        ]
        revisor = next((r for r in ctx.resultados if r.agente == "revisor_maestro"), None)
        reporte.integridad_ok = bool(revisor and revisor.metricas.get("diferencias_integridad") == 0)
        reporte.metricas = dict(revisor.metricas) if revisor else {}
        reporte.fin = datetime.now().isoformat(timespec="seconds")
        reporte.archivos += self._escritor.escribir(reporte, ctx.carpeta_salida)
        return reporte

    def _guardar(self, ctx: ContextoEjecucion) -> ResultadoAgente:
        res = ResultadoAgente(self.NOMBRE_GUARDADO, "Guarda DXF y DWG y verifica lo que guardó AutoCAD", EstadoAgente.EJECUTANDO)
        inicio = time.perf_counter()
        try:
            os.makedirs(ctx.carpeta_salida, exist_ok=True)
            base = f"{ctx.datos.codigo or 'PLANOS'}_PLANOS-IA"
            dxf = os.path.join(ctx.carpeta_salida, base + ".dxf")
            cambiadas = ctx.salida.aplicar_propiedades_capas(ctx.configuracion.capas_plantilla.values())
            if cambiadas:
                res.agregar(Severidad.INFO, f"{len(cambiadas)} capas con el color y la línea de la plantilla", ", ".join(cambiadas))
            vacias = ctx.salida.eliminar_capas_vacias()
            if vacias:
                res.agregar(Severidad.INFO, f"Capas vacías eliminadas: {', '.join(vacias)}")
            ctx.salida.guardar(dxf)
            res.metricas["archivo_dxf"] = dxf
            if self._conversor is None:
                res.agregar(Severidad.AVISO, "AutoCAD no está configurado: solo se generó el DXF")
            else:
                dwg = os.path.join(ctx.carpeta_salida, base + ".dwg")
                self._conversor.dxf_a_dwg(dxf, dwg)
                res.metricas["archivo_dwg"] = dwg
                self._verificar_dwg(ctx, dwg, res)
            res.estado = res.estado_final()
        except Exception as ex:  # noqa: BLE001
            res.agregar(Severidad.CRITICO, f"No se pudo guardar: {ex}")
            res.estado = EstadoAgente.ERROR
        res.duracion_s = round(time.perf_counter() - inicio, 2)
        return res

    def _verificar_dwg(self, ctx: ContextoEjecucion, dwg: str, res: ResultadoAgente) -> None:
        """Vuelve a abrir el DWG guardado por AutoCAD y lo compara con lo que se armó."""
        control = os.path.join(ctx.carpeta_trabajo, "_control_guardado.dxf")
        if os.path.exists(control):
            os.remove(control)
        self._conversor.dwg_a_dxf(dwg, control)
        guardado = self._fabrica.abrir(control, "guardado")
        solo_armado, solo_guardado, ejemplos = ComparadorFirmas().diferencias(ctx.salida, guardado)
        res.metricas["diferencias_dwg"] = solo_armado + solo_guardado
        if solo_armado or solo_guardado:
            res.agregar(Severidad.ERROR, f"El DWG guardado no coincide con lo armado ({solo_armado} / {solo_guardado})", "\n".join(ejemplos))
        else:
            res.agregar(Severidad.INFO, "El DWG guardado por AutoCAD coincide entidad por entidad con lo armado")
        os.remove(control)
