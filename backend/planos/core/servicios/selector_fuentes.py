from __future__ import annotations

from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.tipos.tipo_marco import TipoMarco


class SelectorFuentes:
    """Cuando CYPE exportó el mismo contenido en varios DWG (p. ej. ZAPATAS.DWG y EST.DWG),
    se usa el DWG modificado más recientemente. Devuelve los marcos elegidos y los avisos."""

    def elegir(self, fuentes: list[FuenteCype], tipo: TipoMarco) -> tuple[list[Marco], list[str]]:
        con_tipo = [f for f in fuentes if any(m.tipo is tipo for m in f.marcos)]
        if not con_tipo:
            return [], []
        elegida = max(con_tipo, key=lambda f: f.fecha_modificacion)
        avisos = []
        if len(con_tipo) > 1:
            otras = ", ".join(f.nombre for f in con_tipo if f is not elegida)
            avisos.append(
                f"'{tipo.value}' aparece en varios DWG; se usó el más reciente '{elegida.nombre}' (también en: {otras})"
            )
        return [m for m in elegida.marcos if m.tipo is tipo], avisos

    def elegir_por_nombre(
        self, fuentes: list[FuenteCype], tipo: TipoMarco
    ) -> tuple[list[Marco], list[str]]:
        """Para plantas y despieces de vigas: cada marco se identifica por sus nombres de vigas;
        si dos marcos comparten vigas, gana el del DWG más reciente."""
        fechas = {f.nombre: f.fecha_modificacion for f in fuentes}
        marcos = sorted(
            (m for f in fuentes for m in f.marcos if m.tipo is tipo),
            key=lambda m: -fechas[m.fuente],
        )
        elegidos: list[Marco] = []
        vistos: set[str] = set()
        avisos: list[str] = []
        for m in marcos:
            nombres = set(m.nombres_vigas)
            repetidos = nombres & vistos
            if nombres and repetidos == nombres:
                avisos.append(
                    f"Se descartó el marco {m.clave}: sus vigas ya están en un DWG más reciente"
                )
                continue
            if repetidos:
                avisos.append(
                    f"El marco {m.clave} repite {len(repetidos)} vigas de un DWG más reciente; se usan las más recientes"
                )
            elegidos.append(m)
            vistos |= nombres
        return elegidos, avisos
