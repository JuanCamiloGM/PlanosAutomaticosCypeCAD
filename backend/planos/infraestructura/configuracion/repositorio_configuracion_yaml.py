from __future__ import annotations

import os
from dataclasses import fields, replace

import yaml

from planos.core.contratos.i_repositorio_configuracion import IRepositorioConfiguracion
from planos.core.modelos.config_columnas import ConfigColumnas
from planos.core.modelos.config_ejes import ConfigEjes
from planos.core.modelos.config_hoja import ConfigHoja
from planos.core.modelos.config_placa import ConfigPlaca
from planos.core.modelos.config_titulos import ConfigTitulos
from planos.core.modelos.config_zapatas import ConfigZapatas
from planos.core.modelos.configuracion import Configuracion
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.def_regla import DefRegla
from planos.core.tipos.severidad import Severidad
from planos.core.modelos.def_estilo_cota import DefEstiloCota
from planos.core.modelos.def_estilo_texto import DefEstiloTexto


class RepositorioConfiguracionYaml(IRepositorioConfiguracion):
    """Lee config/catalogos/*.yaml y valida que no falte nada antes de correr."""

    def __init__(self, carpeta_catalogos: str) -> None:
        self._carpeta = carpeta_catalogos

    def cargar(self) -> Configuracion:
        capas_y = self._leer("capas.yaml")["capas"]
        estilos_y = self._leer("estilos.yaml")
        hoja_y = self._leer("hoja.yaml")
        capas = {
            nombre: DefCapa(
                nombre=nombre,
                color=int(d["color"]),
                tipo_linea=d.get("tipo_linea", "Continuous"),
                grosor_mm=d.get("grosor"),
                no_imprimir=bool(d.get("no_imprimir", False)),
                agentes=tuple(d.get("agentes") or ()),
                uso=d.get("uso", ""),
            )
            for nombre, d in capas_y.items()
        }
        textos = {
            n: DefEstiloTexto(n, d["fuente"], float(d.get("altura", 0.0)), float(d.get("ancho", 1.0)))
            for n, d in estilos_y["estilos_texto"].items()
        }
        cotas = {
            n: DefEstiloCota(n, d["estilo_texto"], dict(d.get("variables") or {}))
            for n, d in estilos_y["estilos_cota"].items()
        }
        plantilla = self._leer_opcional("plantilla.yaml")
        capas_plantilla = self._capas_plantilla(plantilla.get("capas") or {})
        capas = {n: self._con_plantilla(c, capas_plantilla.get(n)) for n, c in capas.items()}
        textos = self._textos_plantilla(textos, plantilla.get("estilos_texto") or {})
        cotas = self._cotas_plantilla(cotas, plantilla.get("estilos_cota") or {})
        usos = estilos_y.get("usos", {})
        config = Configuracion(
            capas=capas,
            estilos_texto=textos,
            estilos_cota=cotas,
            hoja=self._dc(ConfigHoja, hoja_y.get("hoja", {})),
            ejes=self._dc(ConfigEjes, hoja_y.get("ejes", {})),
            zapatas=self._dc(ConfigZapatas, hoja_y.get("zapatas", {})),
            placa=self._dc(ConfigPlaca, hoja_y.get("placa", {})),
            titulos=self._dc(ConfigTitulos, hoja_y.get("titulos", {})),
            columnas=self._dc(ConfigColumnas, hoja_y.get("columnas", {})),
            cota_general=usos.get("cota_general", "50 - 10"),
            cota_viguetas=usos.get("cota_viguetas", "50 - 10 - VIGUETAS"),
            cota_ejes=usos.get("cota_ejes", "COTA EJES"),
            capa_cotas=usos.get("capa_cotas", "ACOTA"),
            rotulo=self._leer("rotulo.yaml") | {"reserva_columnas_alto": hoja_y.get("hoja", {}).get("reserva_columnas_alto", 8.0)},
            cuadro=self._leer("cuadro.yaml"),
            capas_plantilla=capas_plantilla,
            estilos_plantilla={
                n: DefEstiloTexto(n, d["fuente"], float(d.get("altura") or 0.0), float(d.get("factor_ancho") or 1.0))
                for n, d in (plantilla.get("estilos_texto") or {}).items() if d.get("fuente")
            },
            reglas=self._reglas(self._leer_opcional("reglas.yaml").get("reglas") or {}),
        )
        self._validar(config)
        return config

    def _leer(self, nombre: str) -> dict:
        ruta = os.path.join(self._carpeta, nombre)
        with open(ruta, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def _leer_opcional(self, nombre: str) -> dict:
        return self._leer(nombre) if os.path.isfile(os.path.join(self._carpeta, nombre)) else {}

    @staticmethod
    def _reglas(datos: dict) -> dict[str, DefRegla]:
        reglas = {}
        for i, d in datos.items():
            if d.get("verificacion") not in ("automatica", "visual"):
                raise ValueError(f"Regla {i}: verificacion debe ser automatica o visual")
            reglas[i] = DefRegla(i, d["titulo"], Severidad(d.get("severidad", "error")),
                                 d["verificacion"] == "automatica", d.get("origen", ""))
        return reglas

    @staticmethod
    def _capas_plantilla(datos: dict) -> dict[str, DefCapa]:
        return {
            n: DefCapa(
                nombre=n,
                color=int(d["color"]),
                tipo_linea=d.get("tipo_linea") or "Continuous",
                grosor_mm=d.get("grosor"),
                no_imprimir=not d.get("imprimir", True),
            )
            for n, d in datos.items()
        }

    @staticmethod
    def _con_plantilla(capa: DefCapa, de_plantilla: DefCapa | None) -> DefCapa:
        """La plantilla del usuario manda en el aspecto; el estándar, en quién puede escribir."""
        if de_plantilla is None:
            return capa
        return replace(capa, color=de_plantilla.color, tipo_linea=de_plantilla.tipo_linea, grosor_mm=de_plantilla.grosor_mm)

    @staticmethod
    def _textos_plantilla(textos: dict[str, DefEstiloTexto], datos: dict) -> dict[str, DefEstiloTexto]:
        salida = dict(textos)
        for n in textos:
            d = datos.get(n)
            if d:
                salida[n] = DefEstiloTexto(n, d.get("fuente") or textos[n].fuente, float(d.get("altura") or 0.0),
                                           float(d.get("factor_ancho") or 1.0))
        return salida

    @staticmethod
    def _cotas_plantilla(cotas: dict[str, DefEstiloCota], datos: dict) -> dict[str, DefEstiloCota]:
        salida = dict(cotas)
        for n, ec in cotas.items():
            d = datos.get(n)
            if not d:
                continue
            variables = {**ec.variables, **(d.get("variables") or {})}
            if d.get("flecha"):
                variables["dimblk"] = d["flecha"]
            salida[n] = DefEstiloCota(n, d.get("estilo_texto") or ec.estilo_texto, variables)
        return salida

    @staticmethod
    def _dc(clase, datos: dict):
        validos = {f.name for f in fields(clase)}
        desconocidos = set(datos) - validos - {"reserva_columnas_alto"}
        if desconocidos:
            raise ValueError(f"Claves desconocidas para {clase.__name__}: {sorted(desconocidos)}")
        return clase(**{k: v for k, v in datos.items() if k in validos})

    @staticmethod
    def _validar(c: Configuracion) -> None:
        for uso in (c.cota_general, c.cota_viguetas, c.cota_ejes):
            if uso not in c.estilos_cota:
                raise ValueError(f"El estilo de cota '{uso}' no está definido en estilos.yaml")
        for ec in c.estilos_cota.values():
            if ec.estilo_texto not in c.estilos_texto:
                raise ValueError(f"El estilo de cota '{ec.nombre}' usa un estilo de texto inexistente")
        if c.capa_cotas not in c.capas:
            raise ValueError(f"La capa de cotas '{c.capa_cotas}' no está en el estándar")
