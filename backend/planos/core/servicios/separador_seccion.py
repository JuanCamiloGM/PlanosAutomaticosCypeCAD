from __future__ import annotations

from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.entidad_dibujo import EntidadDibujo


class SeparadorSeccion:
    """Divide un despiece de viga en su alzado y sus secciones transversales (a la derecha).

    Se separa por posición, no por capa: el contorno de la sección está en capas SEC_*, pero sus
    barras y estribos están en ARM_*, igual que las del alzado. Una sección siempre se mueve entera.
    """

    def __init__(self, cype: ConfigCype) -> None:
        self._cype = cype

    def separar(self, entidades: list[EntidadDibujo]) -> tuple[list[EntidadDibujo], list[EntidadDibujo]] | None:
        """(alzado, secciones), o None si no se distinguen con seguridad (entonces no se estira)."""
        con_caja = [e for e in entidades if e.caja is not None]
        contornos = [e.caja for e in con_caja if e.capa == self._cype.capa_contorno_seccion]
        if not contornos:
            return con_caja, []
        referencias = (self._cype.capa_contorno_viga_alzado, *self._cype.capas_elasticas)
        alzado = [e.caja.xmax for e in con_caja if e.capa in referencias]
        if not alzado or max(alzado) >= min(c.xmin for c in contornos):
            return None
        limite = (max(alzado) + min(c.xmin for c in contornos)) / 2
        return ([e for e in con_caja if e.caja.centro.x <= limite], [e for e in con_caja if e.caja.centro.x > limite])
