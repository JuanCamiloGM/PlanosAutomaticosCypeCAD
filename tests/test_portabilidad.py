import os
import tempfile

from planos.composicion.localizador_autocad import LocalizadorAutocad
from planos.infraestructura.autocad.conversor_accoreconsole import ConversorAccoreconsole


def test_carpeta_temporal_ascii_aunque_el_usuario_tenga_tildes(monkeypatch, tmp_path):
    monkeypatch.setattr(tempfile, "gettempdir", lambda: r"C:\Users\José\AppData\Local\Temp")
    monkeypatch.setenv("PUBLIC", str(tmp_path))
    if not str(tmp_path).isascii():
        return
    carpeta = ConversorAccoreconsole._temporal()
    assert carpeta.isascii() and carpeta.startswith(str(tmp_path))


def test_localiza_la_version_mas_reciente(monkeypatch, tmp_path):
    for v in ("2021", "2024"):
        d = tmp_path / "Autodesk" / f"AutoCAD {v}"
        d.mkdir(parents=True)
        (d / "accoreconsole.exe").write_bytes(b"")
    monkeypatch.setenv("ProgramW6432", str(tmp_path))
    monkeypatch.setenv("ProgramFiles", str(tmp_path))
    ruta = LocalizadorAutocad().localizar(r"C:\no\existe\accoreconsole.exe")
    assert "AutoCAD 2024" in ruta
    configurada = tmp_path / "Autodesk" / "AutoCAD 2021" / "accoreconsole.exe"
    assert LocalizadorAutocad().localizar(str(configurada)) == str(configurada)
