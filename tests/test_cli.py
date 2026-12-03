import json

from planos.aplicacion.solicitud_invalida import SolicitudInvalida
from planos.cli.aplicacion_cli import AplicacionCli
from planos.cli.i_comando import IComando


class _Comando(IComando):
    nombre = "probar"
    ayuda = "prueba"

    def __init__(self, falla=None):
        self._falla = falla

    def configurar(self, parser):
        parser.add_argument("valor")

    def ejecutar(self, args):
        if self._falla:
            raise self._falla
        return {"valor": args.valor}


def test_responde_un_solo_json_con_ok(capsys):
    assert AplicacionCli([_Comando()]).ejecutar(["probar", "Ñandú"]) == 0
    assert json.loads(capsys.readouterr().out) == {"ok": True, "valor": "Ñandú"}


def test_solicitud_invalida_lista_los_errores_y_sale_con_1(capsys):
    codigo = AplicacionCli([_Comando(SolicitudInvalida(["falta numeracion", "falta anio"]))]).ejecutar(["probar", "x"])
    salida = json.loads(capsys.readouterr().out)
    assert codigo == 1 and salida["ok"] is False and salida["errores"] == ["falta numeracion", "falta anio"]


def test_error_conocido_no_revienta(capsys):
    assert AplicacionCli([_Comando(FileNotFoundError("no existe"))]).ejecutar(["probar", "x"]) == 1
    assert "no existe" in json.loads(capsys.readouterr().out)["error"]
