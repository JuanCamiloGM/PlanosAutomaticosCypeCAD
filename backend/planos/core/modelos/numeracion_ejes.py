from dataclasses import dataclass

from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion


@dataclass(frozen=True)
class NumeracionEjes:
    """Cómo se nombran los ejes. Se pregunta al usuario en cada proyecto (nunca se asume).

    letras_en: familia que lleva letras. VERTICAL = ejes verticales (avanzan en X);
    HORIZONTAL = ejes horizontales (avanzan en Y). La otra familia lleva números.
    """

    letras_en: Orientacion
    sentido_x: SentidoNumeracion
    sentido_y: SentidoNumeracion

    def sentido(self, orientacion: Orientacion) -> SentidoNumeracion:
        return self.sentido_x if orientacion is Orientacion.VERTICAL else self.sentido_y

    def usa_letras(self, orientacion: Orientacion) -> bool:
        return orientacion is self.letras_en

    def descripcion(self) -> str:
        fam_l = "verticales (en X)" if self.letras_en is Orientacion.VERTICAL else "horizontales (en Y)"
        sx = "izquierda→derecha" if self.sentido_x is SentidoNumeracion.CRECIENTE else "derecha→izquierda"
        sy = "abajo→arriba" if self.sentido_y is SentidoNumeracion.CRECIENTE else "arriba→abajo"
        return f"letras en ejes {fam_l}; X {sx}; Y {sy}"
