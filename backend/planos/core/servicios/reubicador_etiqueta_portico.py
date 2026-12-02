from __future__ import annotations

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.caja import Caja
from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReubicadorEtiquetaPortico:
    """Mueve el texto "Pórtico N" hacia adentro de la viga, al lado del primer círculo de eje;
    si ahí choca con algo, al lado del segundo. Si no cabe en ninguno, no lo mueve."""

    def __init__(self, capa_portico: str, capa_circulos: str, holgura: float = 0.08) -> None:
        self._capa_portico = capa_portico
        self._capa_circulos = capa_circulos
        self._holgura = holgura

    def reubicar(self, doc: IDocumentoDibujo, ids: list[str]) -> str:
        entidades = doc.entidades(ids=ids)
        etiquetas = [e for e in entidades if e.capa == self._capa_portico and e.tipo.es_texto]
        if len(etiquetas) != 1:
            return f"se esperaba 1 etiqueta de pórtico y hay {len(etiquetas)}"
        etiqueta = etiquetas[0]
        # Referencias de apoyo: círculos (columnas) o cápsulas (vigas que la cargan).
        referencias = sorted(
            (e for e in entidades if e.capa == self._capa_circulos and e.caja is not None
             and e.tipo in (TipoEntidad.CIRCULO, TipoEntidad.POLILINEA)),
            key=lambda e: e.caja.xmin,
        )
        if not referencias or etiqueta.caja is None:
            return "no hay referencias de apoyo en el despiece"
        ancho = etiqueta.caja.ancho
        alto = etiqueta.caja.alto
        otros = [e.caja for e in entidades if e.caja is not None and e.id != etiqueta.id]
        for ref in referencias[:2]:
            c = ref.caja.centro
            x = ref.caja.xmax + self._holgura
            y = c.y - alto / 2
            destino = Caja(x, y, x + ancho, y + alto)
            if any(destino.se_solapa(o, -0.005) for o in otros if o is not ref.caja):
                continue
            dx = destino.xmin - etiqueta.caja.xmin
            dy = destino.ymin - etiqueta.caja.ymin
            doc.transformar([etiqueta.id], Transformacion.traslacion(dx, dy))
            return ""
        return "no cabe junto al primer ni al segundo eje: se dejó donde la puso CYPE"
