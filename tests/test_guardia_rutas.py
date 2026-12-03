import os

import pytest

from planos.aplicacion.guardia_rutas import GuardiaRutas


def test_solo_se_escribe_en_planos_ia_dentro_de_los_proyectos(tmp_path):
    raiz = tmp_path / "DISEÑOS"
    proyecto = raiz / "EST-0390_Casa"
    g = GuardiaRutas(str(raiz), "PLANOS-IA")
    g.exigir_escribible(str(proyecto / "PLANOS-IA" / "2026-12-03"))
    g.exigir_escribible(str(tmp_path / "trabajo" / "img"))  # fuera de los proyectos
    for prohibida in (proyecto / "MODELO" / "x", proyecto / "ENTREGA-V1" / "img", proyecto, raiz / "suelta.json"):
        with pytest.raises(PermissionError):
            g.exigir_escribible(str(prohibida))


def test_protege_tambien_la_carpeta_del_proyecto_fuera_de_la_raiz(tmp_path):
    otro = tmp_path / "D" / "EST-0400"
    g = GuardiaRutas("", "PLANOS-IA")
    with pytest.raises(PermissionError):
        g.exigir_escribible(os.path.join(str(otro), "MODELO", "x.json"), str(otro))
    g.exigir_escribible(os.path.join(str(otro), "planos-ia", "x"), str(otro))
