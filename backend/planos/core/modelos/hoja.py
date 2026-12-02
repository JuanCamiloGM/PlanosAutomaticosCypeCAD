from dataclasses import dataclass, field

from planos.core.modelos.caja import Caja
from planos.core.tipos.tipo_bloque import TipoBloque


@dataclass
class Hoja:
    """Hoja de presentación (A1 a escala 1:50 en el espacio modelo)."""

    indice: int
    caja_papel: Caja
    caja_util: Caja
    tipos: list[TipoBloque] = field(default_factory=list)

    @property
    def nombre(self) -> str:
        return f"E{self.indice}"

    @property
    def requiere_doble_firma(self) -> bool:
        return any(t.es_cimentacion for t in self.tipos)

    @property
    def contenido(self) -> list[str]:
        vistos: list[str] = []
        for tipo in sorted(set(self.tipos), key=lambda t: list(TipoBloque).index(t)):
            if tipo is TipoBloque.RESERVA_COLUMNAS:
                continue  # espacio reservado: las columnas se dibujarán después
            texto = tipo.contenido_rotulo
            if texto not in vistos:
                vistos.append(texto)
        vistos.append("DETALLES CONSTRUCTIVOS")
        return vistos
