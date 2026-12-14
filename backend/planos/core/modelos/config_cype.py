from dataclasses import dataclass, field


@dataclass(frozen=True)
class ConfigCype:
    """Conocimiento sobre las capas que exporta CYPECAD."""

    capa_marco: str = "RECUAD_LIMITES"
    capas_mobiliario: tuple[str, ...] = ("RECUAD_LIMITES", "RECUAD_MARCO", "TABLAS")
    prefijos_mobiliario: tuple[str, ...] = ("TAB_",)
    capa_contorno_zapata: str = "ZAP_CONTORNO"
    capa_columna: str = "COLUMNA_DE_HORMIGON"
    capa_nombre_columna: str = "COLUMNA_REF"
    capa_referencia_cimentacion: str = "CIM_REFEREN"
    capas_vigas_planta: tuple[str, ...] = ("VIG_CARAS", "VIG_DIM_VIGAS", "VIG_REF_PORTICOS")
    capa_nombre_viga: str = "VIG_DIM_VIGAS"
    capas_croquis_alzado: tuple[str, ...] = ("ALZ_CONT_VIG_HORMIGON", "ALZ_CONT_NUDOS")
    capa_contorno_viga_alzado: str = "ALZ_CONT_VIG_HORMIGON"
    capa_contorno_viga_acero: str = "ALZ_CONT_VIG_ACERO"
    # Líneas verticales de referencia que el STRETCH puede alargar o acortar (nada más).
    capas_elasticas: tuple[str, ...] = ("ALZ_REF_COT_LIN_AUX_COTA", "ALZ_COT_COT_LIN_APOYOS")
    # Las secciones transversales de un despiece (capas SEC_*) van al lado del alzado: no se
    # estiran ni cuentan para alinear la fila.
    prefijo_secciones: str = "SEC"
    capa_portico: str = "ALZ_REF_REFERENCIA_PORTICO"
    capa_circulo_columna_alzado: str = "ALZ_REF_REF_REFERENCIA"
    prefijos_despiece_cimentacion: tuple[str, ...] = ("CIM_",)
    capas_cuadro_cargas: tuple[str, ...] = ("CARGCIM", "SEC_SECCION")
    prefijos_planta_cimentacion: tuple[str, ...] = ("ZAP_", "VIG_", "COLUMNA_")
    extra: dict[str, str] = field(default_factory=dict)

    def es_mobiliario(self, capa: str) -> bool:
        return capa in self.capas_mobiliario or capa.startswith(self.prefijos_mobiliario)
