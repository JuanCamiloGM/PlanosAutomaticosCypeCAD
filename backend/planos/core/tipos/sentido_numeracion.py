from enum import Enum


class SentidoNumeracion(Enum):
    """Sentido en que avanza la numeración de una familia de ejes.

    CRECIENTE = de izquierda a derecha (en X) o de abajo hacia arriba (en Y).
    DECRECIENTE = de derecha a izquierda (en X) o de arriba hacia abajo (en Y).
    """

    CRECIENTE = "creciente"
    DECRECIENTE = "decreciente"
