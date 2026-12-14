from __future__ import annotations

from dataclasses import dataclass

from planos.core.modelos.caja import Caja
from planos.core.modelos.punto import Punto
from planos.core.tipos.tipo_entidad import TipoEntidad


@dataclass(frozen=True)
class EntidadDibujo:
    """Vista de solo lectura de una entidad del dibujo. Los agentes nunca la editan directamente."""

    id: str
    tipo: TipoEntidad
    capa: str
    puntos: tuple[Punto, ...]
    caja: Caja | None
    texto: str | None = None
    altura: float | None = None
    radio: float | None = None
    cerrada: bool = False
    estilo: str | None = None  # estilo de texto o de cota
    color: int = 256  # color propio de la entidad (256 = PorCapa)
    fondo: bool = False  # texto con fondo enmascarado
    rotacion: float = 0.0  # grados: rotación del texto o dirección de la cota

    @property
    def texto_plano(self) -> str:
        """Texto sin códigos de formato MTEXT."""
        from planos.core.servicios.limpiador_mtexto import LimpiadorMtexto

        return LimpiadorMtexto().limpiar(self.texto or "")
