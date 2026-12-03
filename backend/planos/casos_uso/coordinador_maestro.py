from __future__ import annotations

import copy
import time

from planos.core.contratos.i_agente import IAgente
from planos.core.contratos.i_notificador import INotificador
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.evento_progreso import EventoProgreso
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.verificador_integridad import VerificadorIntegridad
from planos.core.tipos.estado_agente import EstadoAgente
from planos.core.tipos.severidad import Severidad


class CoordinadorMaestro:
    """El maestro coordina a los agentes, no solo los revisa al final.

    Por cada agente:
      1. Si depende de un agente que fue revertido, no se ejecuta (y se dice por qué).
      2. Se ejecuta dentro de su propio "paso" del dibujo (todo queda en un diario).
      3. Se verifica la integridad. Si el agente alteró algo de CYPE, escribió donde no debía
         o se cayó a mitad de trabajo, se deshace exactamente lo que hizo (dibujo y estado)
         y la corrida sigue con los demás.
    """

    NOMBRE = "maestro_coordinador"

    def __init__(self, notificador: INotificador) -> None:
        self._notificador = notificador

    def ejecutar(self, agentes: list[IAgente], ctx: ContextoEjecucion, total: int) -> ResultadoAgente:
        registro = ResultadoAgente(self.NOMBRE, "Coordina los agentes y revierte los que fallan", EstadoAgente.EJECUTANDO)
        inicio = time.perf_counter()
        verificador = VerificadorIntegridad(capas_elasticas=ctx.configuracion.cype.capas_elasticas)
        revertidos: set[str] = set()
        diferencias_previas = self._diferencias(verificador, ctx)
        for paso, agente in enumerate(agentes, start=1):
            bloqueo = [r for r in agente.requiere if r in revertidos]
            if bloqueo:
                resultado = ResultadoAgente(agente.nombre, agente.descripcion, EstadoAgente.OMITIDO)
                resultado.agregar(Severidad.AVISO, f"No se ejecutó: depende de {', '.join(bloqueo)}, que fue revertido")
                ctx.resultados.append(resultado)
                revertidos.add(agente.nombre)
                self._publicar(agente, resultado, paso, total)
                continue
            self._notificador.publicar(EventoProgreso(agente.nombre, EstadoAgente.EJECUTANDO, agente.descripcion, paso, total))
            respaldo = self._respaldo(ctx)
            ctx.salida.comenzar_paso(agente.nombre)
            resultado = agente.ejecutar(ctx)
            ctx.salida.comenzar_paso("")
            motivo = ""
            if any(h.severidad is Severidad.CRITICO for h in resultado.hallazgos):
                motivo = "el agente se cayó a mitad de trabajo"
            else:
                diferencias = self._diferencias(verificador, ctx)
                nuevas = diferencias - diferencias_previas
                if nuevas:
                    motivo = f"rompió la integridad ({len(nuevas)} diferencias): " + "; ".join(sorted(nuevas)[:5])
                diferencias_previas = diferencias if not nuevas else diferencias_previas
            if motivo:
                deshechas = ctx.salida.revertir_paso(agente.nombre)
                self._restaurar(ctx, respaldo)
                revertidos.add(agente.nombre)
                resultado.agregar(Severidad.ERROR, f"Revertido por el maestro: {motivo}", f"{deshechas} operaciones deshechas")
                resultado.estado = EstadoAgente.ERROR
                registro.agregar(Severidad.ERROR, f"Se revirtió '{agente.nombre}': {motivo}")
                # Se vuelve a verificar: un cambio hecho por fuera del contrato no se puede deshacer.
                restantes = self._diferencias(verificador, ctx) - diferencias_previas
                if restantes:
                    registro.agregar(
                        Severidad.CRITICO,
                        f"'{agente.nombre}' hizo cambios que no se pudieron deshacer: revise el dibujo",
                        "; ".join(sorted(restantes)[:10]),
                    )
                    diferencias_previas |= restantes  # ya atribuidas: no se culpa a los agentes siguientes
            ctx.resultados.append(resultado)
            self._publicar(agente, resultado, paso, total)
        registro.metricas["agentes"] = len(agentes)
        registro.metricas["revertidos"] = len(revertidos)
        if not revertidos:
            registro.agregar(Severidad.INFO, "Ningún agente tuvo que revertirse")
        registro.estado = registro.estado_final()
        registro.duracion_s = round(time.perf_counter() - inicio, 2)
        return registro

    @staticmethod
    def _diferencias(verificador: VerificadorIntegridad, ctx: ContextoEjecucion) -> set[str]:
        return set(verificador.verificar(ctx.salida, ctx.documentos_fuente, ctx.configuracion.capas).diferencias)

    @staticmethod
    def _respaldo(ctx: ContextoEjecucion) -> dict:
        return {
            "bloques": copy.deepcopy(ctx.bloques),
            "hojas": copy.deepcopy(ctx.hojas),
            "zapatas": list(ctx.zapatas),
            "ejes": copy.deepcopy(ctx.ejes_por_bloque),
            "parametros": ctx.parametros_diseno,
            "zona": ctx.zona_trabajo_x,
        }

    @staticmethod
    def _restaurar(ctx: ContextoEjecucion, r: dict) -> None:
        ctx.bloques, ctx.hojas, ctx.zapatas = r["bloques"], r["hojas"], r["zapatas"]
        ctx.ejes_por_bloque, ctx.parametros_diseno = r["ejes"], r["parametros"]

    def _publicar(self, agente: IAgente, resultado: ResultadoAgente, paso: int, total: int) -> None:
        ultimo = resultado.hallazgos[-1].mensaje if resultado.hallazgos else ""
        self._notificador.publicar(EventoProgreso(agente.nombre, resultado.estado, ultimo, paso, total))
