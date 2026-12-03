from __future__ import annotations

from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.tipos.tipo_entidad import TipoEntidad


class MedidorEscala:
    """Compara el valor escrito en las cotas de CYPE con la longitud que miden en el dibujo.

    En un dibujo a escala real (metros) la razón es 1 (cotas en m) o 100 (cotas en cm). Otra
    razón indica que el marco se exportó a otra escala y no se debe mezclar con los demás.
    Devuelve el factor (1.0 = correcto) o None si no hay suficientes cotas para decidir.
    """

    MINIMO_COTAS = 5
    # Solo cotas de planta y de alzado: CYPE dibuja las secciones y detalles a otra escala (1:25)
    # a propósito, así que sus cotas no sirven para saber la escala del marco.
    # Las elevaciones de columnas tampoco: CYPE las dibuja con otra proporción vertical.
    CAPAS_VALIDAS = ("ALZ_COT_LONGITUD_PROYECTADA", "CIM_COTAS")

    def factor(self, entidades: list[EntidadDibujo]) -> float | None:
        razones = []
        for e in entidades:
            if e.tipo is not TipoEntidad.COTA or len(e.puntos) < 3 or e.capa not in self.CAPAS_VALIDAS:
                continue
            try:
                valor = float((e.texto or "").strip().replace(",", "."))
            except ValueError:
                continue
            medida = e.puntos[1].distancia(e.puntos[2])
            if valor <= 0 or medida <= 1e-6:
                continue
            r = valor / medida
            razones.append(r / 100.0 if r > 20 else r)
        if len(razones) < self.MINIMO_COTAS:
            return None
        razones.sort()
        return razones[len(razones) // 2]
