from __future__ import annotations

import os
from dataclasses import fields

import yaml

from planos.core.contratos.i_repositorio_configuracion import IRepositorioConfiguracion
from planos.core.modelos.config_ejes import ConfigEjes
from planos.core.modelos.config_hoja import ConfigHoja
from planos.core.modelos.config_titulos import ConfigTitulos
from planos.core.modelos.config_zapatas import ConfigZapatas
from planos.core.modelos.configuracion import Configuracion
from planos.core.modelos.def_capa import DefCapa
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
        usos = estilos_y.get("usos", {})
        config = Configuracion(
            capas=capas,
            estilos_texto=textos,
            estilos_cota=cotas,
            hoja=self._dc(ConfigHoja, hoja_y.get("hoja", {})),
            ejes=self._dc(ConfigEjes, hoja_y.get("ejes", {})),
            zapatas=self._dc(ConfigZapatas, hoja_y.get("zapatas", {})),
            titulos=self._dc(ConfigTitulos, hoja_y.get("titulos", {})),
            cota_general=usos.get("cota_general", "50 - 10"),
            cota_viguetas=usos.get("cota_viguetas", "50 - 10 - VIGUETAS"),
            cota_ejes=usos.get("cota_ejes", "COTA EJES"),
            capa_cotas=usos.get("capa_cotas", "ACOTA"),
            rotulo=self._leer("rotulo.yaml") | {"reserva_columnas_alto": hoja_y.get("hoja", {}).get("reserva_columnas_alto", 8.0)},
            cuadro=self._leer("cuadro.yaml"),
        )
        self._validar(config)
        return config

    def _leer(self, nombre: str) -> dict:
        ruta = os.path.join(self._carpeta, nombre)
        with open(ruta, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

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
