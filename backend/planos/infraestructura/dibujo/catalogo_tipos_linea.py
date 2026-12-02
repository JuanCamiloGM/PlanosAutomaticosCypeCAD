class CatalogoTiposLinea:
    """Definiciones de tipos de línea estándar de AutoCAD (acad.lin) que puede pedir el estándar
    de capas. Formato ezdxf: [largo total, trazo, -hueco, ...]."""

    _PATRONES = {
        "HIDDEN": ("Hidden __ __ __ __", [0.375, 0.25, -0.125]),
        "HIDDEN2": ("Hidden (.5x) _ _ _ _", [0.1875, 0.125, -0.0625]),
        "DASHED": ("Dashed __ __ __", [0.75, 0.5, -0.25]),
        "DASHED2": ("Dashed (.5x) _ _ _", [0.375, 0.25, -0.125]),
        "CENTER": ("Center ____ _ ____", [2.0, 1.25, -0.25, 0.25, -0.25]),
    }

    def definicion(self, nombre: str) -> tuple[str, list[float]] | None:
        return self._PATRONES.get(nombre.upper())
