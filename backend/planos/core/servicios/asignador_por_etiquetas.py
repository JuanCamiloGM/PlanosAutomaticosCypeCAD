from __future__ import annotations

from dataclasses import dataclass, field

from planos.core.modelos.caja import Caja
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.servicios.agrupador_proximidad import AgrupadorProximidad


@dataclass
class GrupoEtiquetado:
    etiqueta: str
    ancla: Punto
    ids: list[str] = field(default_factory=list)
    caja: Caja | None = None


class AsignadorPorEtiquetas:
    """Reparte un despiece de CYPE entre sus etiquetas ("C1", "Pórtico 3"...), que CYPE pone
    arriba a la izquierda de cada dibujo.

    1. Las entidades se agrupan en dibujos compactos (piezas que se tocan o casi).
    2. Cada dibujo va a la etiqueta más cercana que esté arriba y a la izquierda de su esquina
       superior izquierda; la distancia vertical pesa el doble (los despieces crecen a la derecha).
    3. Refinamiento: el "núcleo" de cada grupo son sus dibujos que arrancan en el borde izquierdo
       (junto a la etiqueta). Un dibujo contenido en el núcleo de un grupo, o que está a su
       derecha a la misma altura (secciones, cotas), pertenece a ese grupo.
    4. Se exige que los grupos resultantes no se monten unos sobre otros.
    """

    VENTANA_NUCLEO = 1.0

    def __init__(
        self,
        tolerancia_dibujo: float = 0.12,
        holgura_horizontal: float = 0.35,
        holgura_vertical: float = 0.2,
        peso_horizontal: float = 0.5,
    ) -> None:
        self._tol = tolerancia_dibujo
        self._hh = holgura_horizontal
        self._hv = holgura_vertical
        self._peso_h = peso_horizontal
        self._agrupador = AgrupadorProximidad()

    def asignar(
        self,
        etiquetas: list[tuple[str, Punto]],
        entidades: list[EntidadDibujo],
        ids_etiquetas: list[str] | None = None,
    ) -> tuple[list[GrupoEtiquetado], list[str], list[str]]:
        """'ids_etiquetas' (mismo orden que 'etiquetas') son las entidades de texto de las etiquetas:
        van directo a su grupo y no participan en la agrupación (no deben unir dos dibujos)."""
        grupos = [GrupoEtiquetado(n, p) for n, p in etiquetas]
        propias = set(ids_etiquetas or [])
        if ids_etiquetas:
            for g, i in zip(grupos, ids_etiquetas):
                g.ids.append(i)
        sin_caja = [e.id for e in entidades if e.caja is None and e.id not in propias]
        con_caja = [e for e in entidades if e.caja is not None and e.id not in propias]
        if not grupos:
            return [], [e.id for e in entidades], ["No hay etiquetas para agrupar"]
        sin_asignar: list[str] = list(sin_caja)
        componentes = []
        for componente in self._agrupador.agrupar([e.caja for e in con_caja], self._tol):
            miembros = [con_caja[i] for i in componente]
            componentes.append((miembros, Caja.union([m.caja for m in miembros])))
        asignacion = {i: self._mejor(grupos, caja) for i, (_, caja) in enumerate(componentes)}
        nucleos = self._nucleos(grupos, componentes, asignacion)
        for i, (_, caja) in enumerate(componentes):
            refinado = self._por_nucleo(caja, nucleos)
            if refinado is not None:
                asignacion[i] = refinado
        for i, (miembros, caja) in enumerate(componentes):
            grupo = asignacion[i]
            if grupo is None:
                sin_asignar += [m.id for m in miembros]
                continue
            grupo.ids += [m.id for m in miembros]
            grupo.caja = caja if grupo.caja is None else Caja.union([grupo.caja, caja])
        problemas = []
        ocupados = [g for g in grupos if g.caja is not None]
        for i, a in enumerate(ocupados):
            for b in ocupados[i + 1:]:
                if a.caja.se_solapa(b.caja, -0.05):
                    problemas.append(f"Los dibujos de '{a.etiqueta}' y '{b.etiqueta}' se solapan")
        return grupos, sin_asignar, problemas

    def _nucleos(self, grupos, componentes, asignacion) -> dict[int, tuple[GrupoEtiquetado, Caja]]:
        nucleos: dict[int, tuple[GrupoEtiquetado, Caja]] = {}
        for gi, g in enumerate(grupos):
            cajas = [
                caja for i, (_, caja) in enumerate(componentes)
                if asignacion[i] is g and g.ancla.x - self._hh <= caja.xmin <= g.ancla.x + self.VENTANA_NUCLEO
                and caja.ymax >= g.ancla.y - self.VENTANA_NUCLEO
            ]
            if cajas:
                nucleos[gi] = (g, Caja.union(cajas))
        return nucleos

    def _por_nucleo(self, caja: Caja, nucleos) -> GrupoEtiquetado | None:
        centro = caja.centro
        contenedores = [g for g, n in nucleos.values() if n.contiene(caja, 0.05)]
        if len(contenedores) == 1:
            return contenedores[0]
        mejor, distancia = None, float("inf")
        for g, n in nucleos.values():
            if n.ymin - 0.05 <= centro.y <= n.ymax + 0.05 and n.xmax <= caja.xmin + 0.05:
                d = caja.xmin - n.xmax
                if d < distancia:
                    mejor, distancia = g, d
        return mejor if distancia <= 3.0 else None

    def _mejor(self, grupos: list[GrupoEtiquetado], caja: Caja) -> GrupoEtiquetado | None:
        mejor, puntaje = None, float("inf")
        for g in grupos:
            dx, dy = caja.xmin - g.ancla.x, g.ancla.y - caja.ymax
            if dx < -self._hh or dy < -self._hv:
                continue
            p = max(dy, 0.0) + self._peso_h * max(dx, 0.0)
            if p < puntaje:
                mejor, puntaje = g, p
        return mejor
