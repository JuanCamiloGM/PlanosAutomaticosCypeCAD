from __future__ import annotations

from planos.core.modelos.elemento_empaque import Elemento
from planos.core.modelos.ubicacion_empaque import Ubicacion


class EmpaquetadorEstantes:
    """Acomoda elementos por filas (estantes) respetando el orden.

    Cada fila se llena de izquierda a derecha y sus elementos se alinean por su 'ancla' (el eje
    de la viga); si el ancla es 0 quedan alineados por arriba. Si el siguiente elemento no cabe, se busca
    más adelante uno del mismo grupo (p. ej. del mismo piso) que sí quepa, para no dejar
    huecos; nunca se adelanta un elemento de otro grupo. Las filas se alinean por arriba.
    """

    def empaquetar(
        self, elementos: list[Elemento], ancho_max: float, separacion: float
    ) -> list[Ubicacion]:
        pendientes = list(elementos)
        ubicaciones: list[Ubicacion] = []
        y_sup = 0.0
        fila = 0
        while pendientes:
            x = 0.0
            alto_fila = 0.0
            en_fila: list[Elemento] = []
            i = 0
            while i < len(pendientes):
                e = pendientes[i]
                necesario = e.ancho if not en_fila else x + separacion + e.ancho
                if necesario <= ancho_max + 1e-9 or not en_fila:
                    grupo_fila = en_fila[0].grupo if en_fila else e.grupo
                    if en_fila and i > 0 and e.grupo != grupo_fila:
                        i += 1
                        continue
                    x_e = 0.0 if not en_fila else x + separacion
                    ubicaciones.append(Ubicacion(e.clave, x_e, y_sup, fila))
                    x = x_e + e.ancho
                    en_fila.append(e)
                    pendientes.pop(i)
                    continue
                # No cabe: solo se permite adelantar elementos del mismo grupo que la fila.
                if e.grupo != en_fila[0].grupo:
                    break
                i += 1
            # Alineación por eje: los de la misma familia, con el eje a la misma altura. Dos familias
            # en una fila (vigas y columnas, columnas y cuadro) no comparten eje: cada una sube al tope.
            profundidad: dict[str, float] = {}
            for e in en_fila:
                profundidad[e.familia] = max(profundidad.get(e.familia, 0.0), e.ancla)
            por_clave = {e.clave: e for e in en_fila}
            for i, u in enumerate(ubicaciones):
                if u.fila == fila and u.clave in por_clave:
                    desfase = profundidad[por_clave[u.clave].familia] - por_clave[u.clave].ancla
                    ubicaciones[i] = Ubicacion(u.clave, u.x, u.y_sup - desfase, u.fila, desfase)
                    alto_fila = max(alto_fila, desfase + por_clave[u.clave].alto)
            y_sup -= alto_fila + separacion
            fila += 1
        return ubicaciones
