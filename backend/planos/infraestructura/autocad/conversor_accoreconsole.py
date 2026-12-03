from __future__ import annotations

import os
import shutil
import subprocess
import tempfile

from planos.core.contratos.i_conversor_dwg import IConversorDwg


class ConversorAccoreconsole(IConversorDwg):
    """Convierte con la consola de AutoCAD sin interfaz (accoreconsole.exe).

    Siempre trabaja sobre una copia en una carpeta temporal propia: el DWG original nunca
    se abre directamente ni se puede guardar encima. Los guiones de AutoCAD solo admiten rutas
    en ASCII: si la carpeta temporal del usuario tiene tildes o Ñ, se usa una carpeta pública.
    """

    def __init__(self, ruta_accoreconsole: str, tiempo_maximo_s: int = 900) -> None:
        if not os.path.isfile(ruta_accoreconsole):
            raise FileNotFoundError(f"No se encontró accoreconsole.exe en: {ruta_accoreconsole}")
        self._exe = ruta_accoreconsole
        self._tiempo = tiempo_maximo_s

    def dwg_a_dxf(self, ruta_dwg: str, ruta_dxf: str) -> None:
        with tempfile.TemporaryDirectory(prefix="planos_", dir=self._temporal()) as tmp:
            copia = os.path.join(tmp, "origen.dwg")
            shutil.copy2(ruta_dwg, copia)
            destino = os.path.join(tmp, "salida.dxf")
            self._ejecutar(copia, [f'_.DXFOUT\n"{destino}"\n16'], tmp)
            self._exigir(destino, ruta_dwg)
            shutil.move(destino, ruta_dxf)

    def dxf_a_dwg(self, ruta_dxf: str, ruta_dwg: str) -> None:
        if os.path.exists(ruta_dwg):
            raise FileExistsError(f"No se sobrescribe un DWG existente: {ruta_dwg}")
        with tempfile.TemporaryDirectory(prefix="planos_", dir=self._temporal()) as tmp:
            copia = os.path.join(tmp, "origen.dxf")
            shutil.copy2(ruta_dxf, copia)
            destino = os.path.join(tmp, "salida.dwg")
            self._ejecutar(copia, ["_.ZOOM\n_E", f'_.SAVEAS\n2018\n"{destino}"'], tmp)
            self._exigir(destino, ruta_dxf)
            shutil.move(destino, ruta_dwg)

    @staticmethod
    def _temporal() -> str:
        base = tempfile.gettempdir()
        if base.isascii():
            return base
        publica = os.path.join(os.environ.get("PUBLIC", r"C:\Users\Public"), "PlanosCype", "tmp")
        if not publica.isascii():
            raise RuntimeError(f"No hay una carpeta temporal con ruta ASCII para AutoCAD: {publica}")
        os.makedirs(publica, exist_ok=True)
        return publica

    def _ejecutar(self, archivo: str, comandos: list[str], carpeta: str) -> None:
        guion = os.path.join(carpeta, "guion.scr")
        contenido = "FILEDIA\n0\n" + "\n".join(comandos) + "\n_.QUIT\n_Y\n"
        with open(guion, "w", encoding="ascii", newline="\r\n") as f:
            f.write(contenido)
        bitacora = os.path.join(carpeta, "bitacora.txt")
        with open(bitacora, "wb") as salida:
            try:
                subprocess.run(
                    [self._exe, "/i", archivo, "/s", guion],
                    stdout=salida,
                    stderr=subprocess.STDOUT,
                    timeout=self._tiempo,
                    check=False,
                    cwd=carpeta,
                )
            except subprocess.TimeoutExpired as ex:
                raise TimeoutError(f"AutoCAD no terminó en {self._tiempo} s con {archivo}") from ex

    @staticmethod
    def _exigir(destino: str, origen: str) -> None:
        if not os.path.isfile(destino) or os.path.getsize(destino) == 0:
            raise RuntimeError(f"AutoCAD no generó la salida para {origen}")
