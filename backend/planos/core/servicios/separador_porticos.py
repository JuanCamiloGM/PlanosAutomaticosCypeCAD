from __future__ import annotations

import re

from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.servicios.asignador_por_etiquetas import AsignadorPorEtiquetas
from planos.core.modelos.portico import Portico


class SeparadorPorticos:
    """Separa un marco de despiece de vigas en pórticos (uno por texto "Pórtico N")."""

    _VIGA = re.compile(r"\bV-\d+\b")

    def __init__(self, capa_portico: str, capa_concreto: str = "ALZ_CONT_VIG_HORMIGON", capa_acero: str = "ALZ_CONT_VIG_ACERO") -> None:
        self._capa = capa_portico
        self._concreto = capa_concreto
        self._acero = capa_acero
        self._asignador = AsignadorPorEtiquetas(tolerancia_dibujo=0.05)

    def separar(self, entidades: list[EntidadDibujo]) -> tuple[list[Portico], list[str], list[str]]:
        textos = [e for e in entidades if e.capa == self._capa and e.tipo.es_texto and e.puntos]
        etiquetas = [(e.texto_plano, e.puntos[0]) for e in textos]
        grupos, sin_asignar, problemas = self._asignador.asignar(
            etiquetas,
            entidades,
            [e.id for e in textos],
            es_lateral=lambda e: e.capa.startswith("SEC"),
            es_principal=lambda e: e.capa.startswith("ALZ"),
        )
        por_id = {e.id: e for e in entidades}
        porticos = []
        for g in grupos:
            textos = [por_id[i].texto_plano for i in g.ids if por_id[i].tipo.es_texto]
            vigas = sorted({m.group(0) for t in textos for m in self._VIGA.finditer(t)})
            capas = {por_id[i].capa for i in g.ids}
            concreto, acero = self._concreto in capas, self._acero in capas
            porticos.append(Portico(
                g.etiqueta, tuple(g.ids), tuple(vigas),
                es_metalico=acero and not concreto,
                es_mixto=acero and concreto,
                sin_dibujo=not (acero or concreto),
            ))
        return porticos, sin_asignar, problemas
