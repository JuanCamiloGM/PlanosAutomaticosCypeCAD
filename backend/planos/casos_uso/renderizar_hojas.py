from __future__ import annotations

import os

from planos.core.contratos.i_conversor_dwg import IConversorDwg
from planos.core.contratos.i_fabrica_documentos import IFabricaDocumentos
from planos.core.contratos.i_renderizador_marcos import IRenderizadorMarcos
from planos.core.modelos.caja import Caja
from planos.core.modelos.imagen_zona import ImagenZona
from planos.core.servicios.detector_hojas import DetectorHojas


class RenderizarHojas:
    """Convierte las hojas de un plano (DXF o DWG) en imágenes, para revisarlas a ojo.

    Solo lectura: un DWG se convierte en una copia dentro de la caché, nunca se toca el original.
    Sin zona, se dibuja cada hoja detectada; si no hay hojas, el dibujo completo.
    """

    def __init__(
        self,
        conversor: IConversorDwg | None,
        fabrica: IFabricaDocumentos,
        renderizador: IRenderizadorMarcos,
        detector: DetectorHojas,
        carpeta_cache: str,
    ) -> None:
        self._conversor = conversor
        self._fabrica = fabrica
        self._renderizador = renderizador
        self._detector = detector
        self._cache = carpeta_cache

    def ejecutar(
        self, ruta: str, ancho_px: int, hojas: list[int] | None = None, zona: Caja | None = None
    ) -> list[ImagenZona]:
        documento = self._fabrica.abrir(self._dxf(ruta), os.path.basename(ruta))
        if zona is not None:
            zonas = [("zona pedida", zona, 0)]
        else:
            detectadas = self._detector.detectar(documento.entidades())
            if detectadas:
                numeros = hojas or list(range(1, len(detectadas) + 1))
                fuera = [n for n in numeros if not 1 <= n <= len(detectadas)]
                if fuera:
                    raise ValueError(f"El plano tiene {len(detectadas)} hojas; no existen: {fuera}")
                zonas = [(f"hoja {n} de {len(detectadas)}", detectadas[n - 1], n) for n in numeros]
            else:
                completa = documento.caja_de(e.id for e in documento.entidades())
                if completa is None:
                    raise ValueError("El dibujo está vacío")
                zonas = [("dibujo completo (no se encontraron hojas)", completa, 0)]
        imagenes = self._renderizador.pngs(documento, [z for _, z, _ in zonas], ancho_px)
        return [ImagenZona(d, z, png, n) for (d, z, n), png in zip(zonas, imagenes)]

    def _dxf(self, ruta: str) -> str:
        if not os.path.isfile(ruta):
            raise FileNotFoundError(ruta)
        if ruta.lower().endswith(".dxf"):
            return ruta
        if not ruta.lower().endswith(".dwg"):
            raise ValueError(f"Solo se pueden ver archivos DWG o DXF: {ruta}")
        if self._conversor is None:
            raise RuntimeError("Para ver un DWG se necesita AutoCAD (accoreconsole) configurado")
        destino_dir = os.path.join(self._cache, "_vistas")
        os.makedirs(destino_dir, exist_ok=True)
        marca = f"{int(os.path.getmtime(ruta))}_{os.path.getsize(ruta)}"
        destino = os.path.join(destino_dir, f"{os.path.splitext(os.path.basename(ruta))[0]}_{marca}.dxf")
        if not os.path.isfile(destino):
            self._conversor.dwg_a_dxf(ruta, destino)
        return destino
