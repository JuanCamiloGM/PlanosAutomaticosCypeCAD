from dataclasses import dataclass

from planos.core.tipos.orientacion import Orientacion


@dataclass(frozen=True)
class ParametrosPlaca:
    """Placa aligerada de un nivel. Medidas en metros. Las pide la interfaz al usuario."""

    nivel: str
    ancho_vigueta: float
    altura_placa: float
    separacion_ejes: float
    orientacion: Orientacion
    vacios: tuple[int, ...] = ()  # paños sin placa (escalera, huecos), por su número en el análisis

    def validar(self) -> list[str]:
        errores = []
        if not 0.05 <= self.ancho_vigueta <= 0.30:
            errores.append(f"Ancho de vigueta fuera de rango (0.05–0.30 m): {self.ancho_vigueta}")
        if not 0.10 <= self.altura_placa <= 1.00:
            errores.append(f"Altura de placa fuera de rango (0.10–1.00 m): {self.altura_placa}")
        if self.separacion_ejes <= self.ancho_vigueta:
            errores.append("La separación entre ejes debe ser mayor que el ancho de la vigueta")
        if any(n < 1 for n in self.vacios):
            errores.append(f"Números de paño vacío inválidos: {list(self.vacios)}")
        if self.separacion_ejes > 2.0:
            errores.append(f"Separación entre ejes poco realista (> 2.0 m): {self.separacion_ejes}")
        return errores

    @property
    def separacion_libre(self) -> float:
        return self.separacion_ejes - self.ancho_vigueta
