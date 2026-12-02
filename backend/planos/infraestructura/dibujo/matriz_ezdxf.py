from ezdxf.math import Matrix44

from planos.core.modelos.transformacion import Transformacion


class MatrizEzdxf:
    """Convierte una Transformacion del dominio en una Matrix44 de ezdxf (convención por filas)."""

    def convertir(self, t: Transformacion) -> Matrix44:
        return Matrix44([t.a, t.d, 0, 0, t.b, t.e, 0, 0, 0, 0, 1, 0, t.c, t.f, 0, 1])
