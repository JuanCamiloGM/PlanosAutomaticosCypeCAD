from __future__ import annotations

from dataclasses import replace

from planos.core.modelos.decision import Decision
from planos.core.modelos.fuente_cype import FuenteCype


class AplicadorDecisiones:
    """Aplica las respuestas del usuario: devuelve las fuentes sin los marcos excluidos y el
    registro de qué se decidió (para el reporte). Una decisión sin respuesta toma la opción
    recomendada solo si es la conservadora (no excluye nada); si no, queda sin aplicar."""

    def aplicar(
        self, fuentes: list[FuenteCype], decisiones: list[Decision], respuestas: dict[str, str]
    ) -> tuple[list[FuenteCype], list[str], list[str]]:
        excluidos: set[str] = set()
        registro: list[str] = []
        problemas: list[str] = []
        for d in decisiones:
            elegida_id = respuestas.get(d.clave)
            origen = "usuario"
            if elegida_id is None:
                recomendada = d.opcion(d.recomendada)
                if recomendada is not None and not recomendada.excluir:
                    elegida_id, origen = d.recomendada, "regla por defecto (sin respuesta)"
                else:
                    problemas.append(f"Sin respuesta para: {d.pregunta}")
                    continue
            elegida = d.opcion(elegida_id)
            if elegida is None:
                problemas.append(f"Respuesta inválida '{elegida_id}' para: {d.pregunta}")
                continue
            excluidos |= set(elegida.excluir)
            sugerencia = f"recomendado por {d.origen_recomendacion.value}: {d.opcion(d.recomendada).etiqueta}" if d.opcion(d.recomendada) else ""
            registro.append(f"{d.pregunta} → {elegida.etiqueta} (decidió: {origen}; {sugerencia})")
        filtradas = [
            replace(f, marcos=tuple(m for m in f.marcos if m.clave not in excluidos)) for f in fuentes
        ]
        return filtradas, registro, problemas
