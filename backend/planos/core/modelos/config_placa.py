from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigPlaca:
    """Parámetros de dibujo de la placa aligerada.

    Riostras (nervios transversales): la separación entre ellas, y desde cada viga, no pasa de
    `factor_espesor` veces el espesor de la placa ni de `separacion_maxima` (regla del usuario).
    """

    factor_espesor: float = 10.0
    separacion_maxima: float = 4.0
