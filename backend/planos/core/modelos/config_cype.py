from dataclasses import dataclass, field


@dataclass(frozen=True)
class ConfigCype:
    """Conocimiento sobre las capas que exporta CYPECAD."""

    capa_marco: str = "RECUAD_LIMITES"
    capas_mobiliario: tuple[str, ...] = ("RECUAD_LIMITES", "RECUAD_MARCO", "TABLAS")
    prefijos_mobiliario: tuple[str, ...] = ("TAB_",)
    capa_contorno_zapata: str = "ZAP_CONTORNO"
    capa_columna: str = "COLUMNA_DE_HORMIGON"
    capa_cotas_cimentacion: str = "CIM_COTAS"
    capa_nombre_columna: str = "COLUMNA_REF"
    capa_referencia_cimentacion: str = "CIM_REFEREN"
    capas_vigas_planta: tuple[str, ...] = ("VIG_CARAS", "VIG_DIM_VIGAS", "VIG_REF_PORTICOS")
    capa_nombre_viga: str = "VIG_DIM_VIGAS"
    capas_croquis_alzado: tuple[str, ...] = ("ALZ_CONT_VIG_HORMIGON", "ALZ_CONT_NUDOS")
    capa_contorno_viga_alzado: str = "ALZ_CONT_VIG_HORMIGON"
    capa_contorno_viga_acero: str = "ALZ_CONT_VIG_ACERO"
    # Líneas verticales de referencia que el STRETCH puede alargar o acortar (nada más).
    capas_elasticas: tuple[str, ...] = ("ALZ_REF_COT_LIN_AUX_COTA", "ALZ_COT_COT_LIN_APOYOS")
    capa_contorno_seccion: str = "SEC_CONT_VIG_HORMIGON_SECCION"
    capa_portico: str = "ALZ_REF_REFERENCIA_PORTICO"
    capa_circulo_columna_alzado: str = "ALZ_REF_REF_REFERENCIA"
    prefijos_despiece_cimentacion: tuple[str, ...] = ("CIM_",)
    capas_cuadro_cargas: tuple[str, ...] = ("CARGCIM", "SEC_SECCION")
    prefijos_planta_cimentacion: tuple[str, ...] = ("ZAP_", "VIG_", "COLUMNA_")
    # Despiece de columnas (un recuadro por columna).
    capa_recuadro_columna: str = "ALZADO_LINEAS_DE_LA_TABLA_DE_DESPIECE"
    capa_titulo_columna: str = "ALZADO_TITULO_DE_LA_TABLA_DE_DESPIECE"
    capa_titulos_alzado_columna: str = "ALZADO_TITULOS_DE_LOS_ALZADOS_DE_LAS_COLUMNAS"
    capa_marcas_corte_columna: str = "ALZADO_SEGMENTOS_DE_CORTE_DE_SECCIONES"
    capa_nombres_nivel_columna: str = "ALZADO_NOMBRES_DE_LAS_PLANTAS"
    capas_cotas_nivel_columna: tuple[str, ...] = ("ALZADO_COTAS_DE_LAS_PLANTAS", "ALZADO_COTAS_DE_LAS_LOSAS")
    capas_cuerpo_columna: tuple[str, ...] = ("ALZADO_COLUMNA_DE_HORMIGON", "ALZADO_COLUMNA_METALICA")
    prefijos_seccion_columna: tuple[str, ...] = ("PILCPSECC_", "SECC_")
    capas_contorno_seccion_columna: tuple[str, ...] = ("SECC_HORMIGON", "SECC_METALICA")
    capa_barras_seccion_columna: str = "PILCPSECC_ARM_LONG_REFERENCIA"
    capa_perfil_seccion_columna: str = "SECC_PERFIL"
    capa_estribos_seccion_columna: str = "ARM_TRANSVERSAL_REFERENCIA"
    prefijo_barras_columna: str = "ARM_LONGITUDINAL_"  # más el diámetro
    capas_materiales_columna: tuple[str, ...] = (
        "ALZADO_LINEAS_DE_LA_TABLA_DE_COMPUTO_DEL_CUADRO_DE_COLUMNAS",
        "ALZADO_TEXTOS_DE_LA_TABLA_DE_COMPUTO_DEL_CUADRO_DE_COLUMNAS",
    )
    # Despiece de escaleras.
    prefijo_escalera: str = "ESC_"
    capa_recuadro_escalera: str = "ESC_RECUADRO_DEL_DETALLE"
    capa_titulo_escalera: str = "ESC_TITULO_DEL_RECUADRO"
    extra: dict[str, str] = field(default_factory=dict)

    def es_mobiliario(self, capa: str) -> bool:
        return capa in self.capas_mobiliario or capa.startswith(self.prefijos_mobiliario)

    def es_alzado_columna(self, capa: str) -> bool:
        """Capas que solo existen en el despiece de una columna (recuadro, título, niveles, alzado)."""
        return capa.startswith("ALZADO_")
