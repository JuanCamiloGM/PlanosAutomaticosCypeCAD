class SolicitudInvalida(ValueError):
    """La solicitud de generación tiene datos faltantes o fuera de rango (se listan todos)."""

    def __init__(self, errores: list[str]) -> None:
        super().__init__("; ".join(errores))
        self.errores = list(errores)
