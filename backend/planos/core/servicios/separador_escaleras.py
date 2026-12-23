from __future__ import annotations

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.despiece_escalera import DespieceEscalera
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.tipos.tipo_entidad import TipoEntidad


class SeparadorEscaleras:
    """Separa un marco de escaleras en una pieza por escalera. CYPE las encierra en un recuadro
    con su título arriba (o las exporta sueltas, una por marco). Se deja todo el despiece y se
    quita solo el recuadro y su "Escala 1:50" (la escala va en el rótulo)."""

    TOL = 0.05
    PREFIJO_TITULO = "Escalera"

    def __init__(self, cype: ConfigCype) -> None:
        self._cype = cype

    def separar(self, entidades: list[EntidadDibujo]) -> tuple[list[DespieceEscalera], list[str]]:
        cype = self._cype
        ents = [e for e in entidades if e.caja is not None and e.capa.startswith(cype.prefijo_escalera)]
        titulos = [e for e in ents if e.capa == cype.capa_titulo_escalera and e.texto_plano.strip().startswith(self.PREFIJO_TITULO)]
        recuadro = [e for e in ents if e.capa == cype.capa_recuadro_escalera]
        contenido = [e for e in ents if e.capa not in (cype.capa_recuadro_escalera, cype.capa_titulo_escalera)]
        if not titulos:
            return [], ["la escalera no trae título"] if contenido else []
        cajas = self._recuadros(recuadro)
        if not cajas and len(titulos) == 1:
            cajas = [Caja.union(e.caja for e in ents)]
        escaleras: list[DespieceEscalera] = []
        ubicadas: set[str] = set()
        for t in titulos:
            caja = next((c for c in cajas if c.contiene_punto(t.caja.centro, self.TOL)), None)
            if caja is None:
                return [], [f"{t.texto_plano.strip()}: no se encontró su recuadro"]
            propias = [t] + [e for e in contenido if caja.contiene_punto(e.caja.centro, self.TOL)]
            ubicadas |= {e.id for e in propias}
            escaleras.append(DespieceEscalera(t.texto_plano.strip(), tuple(e.id for e in propias), Caja.union(e.caja for e in propias)))
        sueltas = [e for e in contenido if e.id not in ubicadas]
        problemas = [f"{len(sueltas)} entidades de escalera quedaron fuera de los recuadros"] if sueltas else []
        return escaleras, problemas

    def _recuadros(self, recuadro: list[EntidadDibujo]) -> list[Caja]:
        """La franja del título es una polilínea; el recuadro baja hasta la línea del mismo ancho."""
        cajas = []
        for franja in (e.caja for e in recuadro if e.tipo is TipoEntidad.POLILINEA):
            bases = [e.caja.ymin for e in recuadro if e.tipo is TipoEntidad.LINEA and e.caja.alto < self.TOL
                     and abs(e.caja.xmin - franja.xmin) < self.TOL and abs(e.caja.xmax - franja.xmax) < self.TOL
                     and e.caja.ymin < franja.ymin - self.TOL]
            if bases:
                cajas.append(Caja(franja.xmin, max(bases), franja.xmax, franja.ymax))
        return cajas
