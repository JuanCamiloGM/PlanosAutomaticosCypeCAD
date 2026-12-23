from __future__ import annotations


from planos.core.modelos.elemento_empaque import Elemento
from planos.core.servicios.empaquetador_estantes import EmpaquetadorEstantes
from planos.core.modelos.pieza_pagina import PiezaPagina
from planos.core.modelos.colocacion_pagina import Colocacion


class Paginador:
    """Reparte piezas en hojas. Cada sección (cimentación, plantas, vigas) empieza hoja nueva;
    dentro de la sección se llenan filas en orden y, si una fila no cabe en la hoja, pasa a la
    siguiente. Coordenadas relativas a la esquina superior izquierda del área útil."""

    def __init__(self, empaquetador: EmpaquetadorEstantes) -> None:
        self._emp = empaquetador

    def paginar(
        self,
        piezas: list[PiezaPagina],
        ancho_util: float,
        alto_util: float,
        separacion: float,
        separacion_por_seccion: dict[str, float] | None = None,
    ) -> list[Colocacion]:
        colocaciones: list[Colocacion] = []
        hoja = 0
        secciones: list[str] = []
        for p in piezas:
            if p.seccion not in secciones:
                secciones.append(p.seccion)
        for seccion in secciones:
            de_seccion = [p for p in piezas if p.seccion == seccion]
            elementos = [Elemento(p.clave, p.ancho, p.alto, p.grupo, p.ancla, p.familia) for p in de_seccion]
            por_clave = {p.clave: p for p in de_seccion}
            sep = (separacion_por_seccion or {}).get(seccion, separacion)
            ubic = self._emp.empaquetar(elementos, ancho_util, sep)
            filas: dict[int, list] = {}
            for u in ubic:
                filas.setdefault(u.fila, []).append(u)
            y_actual = 0.0
            primera = True
            for n_fila in sorted(filas):
                fila = filas[n_fila]
                alto_fila = max(u.desfase + por_clave[u.clave].alto for u in fila)
                if not primera and y_actual + alto_fila > alto_util + 1e-9:
                    hoja += 1
                    y_actual = 0.0
                for u in fila:
                    pz = por_clave[u.clave]
                    excede = pz.ancho > ancho_util + 1e-9 or pz.alto > alto_util + 1e-9
                    colocaciones.append(Colocacion(u.clave, hoja, u.x, -y_actual - u.desfase, excede))
                y_actual += alto_fila + sep
                primera = False
            hoja += 1
        return colocaciones
