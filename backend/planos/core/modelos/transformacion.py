from __future__ import annotations

from dataclasses import dataclass

from planos.core.modelos.punto import Punto


@dataclass(frozen=True)
class Transformacion:
    """Transformación afín 2D: x' = a·x + b·y + c ; y' = d·x + e·y + f.

    El dominio solo admite transformaciones rígidas (traslación y espejo), que conservan
    distancias: es la base de la regla de integridad.
    """

    a: float = 1.0
    b: float = 0.0
    c: float = 0.0
    d: float = 0.0
    e: float = 1.0
    f: float = 0.0

    @staticmethod
    def identidad() -> Transformacion:
        return Transformacion()

    @staticmethod
    def traslacion(dx: float, dy: float) -> Transformacion:
        return Transformacion(c=dx, f=dy)

    @staticmethod
    def espejo_horizontal(y_eje: float) -> Transformacion:
        """Refleja respecto a la recta horizontal y = y_eje (lo de abajo pasa arriba)."""
        return Transformacion(e=-1.0, f=2.0 * y_eje)

    def aplicar(self, p: Punto) -> Punto:
        return Punto(self.a * p.x + self.b * p.y + self.c, self.d * p.x + self.e * p.y + self.f)

    def luego(self, otra: Transformacion) -> Transformacion:
        """Composición: primero self, luego otra."""
        return Transformacion(
            a=otra.a * self.a + otra.b * self.d,
            b=otra.a * self.b + otra.b * self.e,
            c=otra.a * self.c + otra.b * self.f + otra.c,
            d=otra.d * self.a + otra.e * self.d,
            e=otra.d * self.b + otra.e * self.e,
            f=otra.d * self.c + otra.e * self.f + otra.f,
        )

    def inversa(self) -> Transformacion:
        det = self.a * self.e - self.b * self.d
        if abs(det) < 1e-12:
            raise ValueError("Transformación no invertible")
        a, b, d, e = self.e / det, -self.b / det, -self.d / det, self.a / det
        return Transformacion(a=a, b=b, c=-(a * self.c + b * self.f), d=d, e=e, f=-(d * self.c + e * self.f))

    @property
    def es_rigida(self) -> bool:
        """Conserva distancias (matriz lineal ortonormal)."""
        tol = 1e-9
        col1 = self.a * self.a + self.d * self.d
        col2 = self.b * self.b + self.e * self.e
        orto = self.a * self.b + self.d * self.e
        return abs(col1 - 1) < tol and abs(col2 - 1) < tol and abs(orto) < tol

    @property
    def es_espejo(self) -> bool:
        return (self.a * self.e - self.b * self.d) < 0
