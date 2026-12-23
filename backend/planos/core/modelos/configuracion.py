from dataclasses import dataclass, field

from planos.core.modelos.config_columnas import ConfigColumnas
from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.config_ejes import ConfigEjes
from planos.core.modelos.config_hoja import ConfigHoja
from planos.core.modelos.config_placa import ConfigPlaca
from planos.core.modelos.config_titulos import ConfigTitulos
from planos.core.modelos.config_zapatas import ConfigZapatas
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.def_regla import DefRegla
from planos.core.modelos.def_estilo_cota import DefEstiloCota
from planos.core.modelos.def_estilo_texto import DefEstiloTexto


@dataclass(frozen=True)
class Configuracion:
    """Toda la configuración del programa (se carga desde config/catalogos/*.yaml)."""

    capas: dict[str, DefCapa]
    estilos_texto: dict[str, DefEstiloTexto]
    estilos_cota: dict[str, DefEstiloCota]
    hoja: ConfigHoja = field(default_factory=ConfigHoja)
    ejes: ConfigEjes = field(default_factory=ConfigEjes)
    zapatas: ConfigZapatas = field(default_factory=ConfigZapatas)
    placa: ConfigPlaca = field(default_factory=ConfigPlaca)
    titulos: ConfigTitulos = field(default_factory=ConfigTitulos)
    columnas: ConfigColumnas = field(default_factory=ConfigColumnas)
    cype: ConfigCype = field(default_factory=ConfigCype)
    cota_general: str = "50 - 10"
    cota_viguetas: str = "50 - 10 - VIGUETAS"
    cota_ejes: str = "COTA EJES"
    capa_cotas: str = "ACOTA"
    rotulo: dict = field(default_factory=dict)
    cuadro: dict = field(default_factory=dict)
    # Capas de la plantilla de dibujo del usuario (EST-0000-PLANTILLA): sus propiedades mandan
    # también sobre las capas que trae CYPE (colores, tipo y grosor de línea).
    capas_plantilla: dict[str, DefCapa] = field(default_factory=dict)
    estilos_plantilla: dict[str, DefEstiloTexto] = field(default_factory=dict)
    reglas: dict[str, DefRegla] = field(default_factory=dict)  # catálogo de reglas acordadas

    def capa(self, nombre: str) -> DefCapa:
        if nombre not in self.capas:
            raise KeyError(f"La capa '{nombre}' no existe en el estándar de capas")
        return self.capas[nombre]
