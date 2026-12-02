from __future__ import annotations

import re

import pymupdf

from planos.core.contratos.i_lector_memoria import ILectorMemoria
from planos.core.modelos.parametros_diseno import ParametrosDiseno


class LectorMemoriaPdf(ILectorMemoria):
    """Lee los parámetros de diseño del texto de la memoria de cálculo (PDF).

    Solo devuelve lo que encuentra escrito; lo que no aparece (p. ej. cargas que vienen como
    imagen) queda en 'faltantes' para el reporte. Nunca inventa ni completa valores.
    """

    _CAMPOS: dict[str, str] = {
        "Aa": r"\bAa\s*:\s*([\d.]+)",
        "Av": r"\bAv\s*:\s*([\d.]+)",
        "Fa": r"\bFa\s*:\s*([\d.]+)",
        "Fv": r"\bFv\s*:\s*([\d.]+)",
        "perfil_suelo": r"\bSuelo\s*:\s*([A-F])\b",
        "coef_importancia": r"\bI\s*:\s*([\d.]+)",
        "zona_amenaza": r"Zona de amenaza s.smica\s+(ALTA|INTERMEDIA|BAJA)",
        "grupo_uso": r"Grupo de uso\s+(IV|III|II|I|\d)\b",
        "sistema_estructural": r"Sistema estructural\s+((?!R0X)[^.]{10,200}?)(?:\.|\s+MEMORIA DE CALCULO)",
        "capacidad_admisible": r"Capacidad admisible de carga \(ton/m.?\)\s*([\d.,]+)",
        "profundidad_cimentacion": r"Nivel de cimentaci.n\s*([\d.,]+)\s*m",
        "tipo_cimentacion": r"Tipo de cimentaci.n\s+(.{5,120}?)\s+Nivel de cimentaci",
        "numero_niveles": r"N.mero de niveles de la edificaci.n\s+(\d+)",
        "fy_longitudinal": r"Refuerzo corrugado longitudinal\s+(\d+)",
        "fy_estribos": r"Refuerzo corrugado estribos\s+(\d+)",
        "carga_viva_entrepiso": r"Carga viva de entre ?piso[^\d]{0,30}([\d.]+)",
        "carga_muerta_entrepiso": r"Carga muerta de entre ?piso[^\d]{0,30}([\d.]+)",
        "carga_viva_cubierta": r"Carga viva de cubierta[^\d]{0,30}([\d.]+)",
        "carga_muerta_cubierta": r"Carga muerta de cubierta[^\d]{0,30}([\d.]+)",
        "nivel_terreno": r"Nivel de terreno\s+(N[+-]\s?[\d.]+)",
        "grado_desempeno": r"Grado de desempe.o[^:]{0,60}?\s(Superior|Bueno|Bajo)\b",
    }
    _ELEMENTOS_CONCRETO = {
        "fc_cimentacion": r"CIMENTACI.N",
        "fc_columnas": r"COLUMNAS",
        "fc_placas": r"PLACAS",
        "fc_vigas": r"VIGAS",
    }

    def __init__(self, paginas_max: int = 40) -> None:
        self._paginas_max = paginas_max

    def leer(self, ruta_pdf: str) -> ParametrosDiseno:
        texto = self._texto(ruta_pdf)
        valores: dict[str, str] = {}
        for campo, patron in self._CAMPOS.items():
            m = re.search(patron, texto, flags=re.IGNORECASE if campo.startswith("carga") else 0)
            if m:
                valores[campo] = " ".join(m.group(1).split()).strip(" ,")
        valores.update(self._concretos(texto))
        for norma, campo in (("A500", "acero_pte"), ("A572", "acero_a572"), ("A1003", "acero_phrc"), ("A653", "acero_galvanizado")):
            m = re.search(norma + r"[^.]{0,80}?Fy\s*=\s*(\d+)", texto)
            if m:
                valores[campo] = m.group(1)
        faltantes = tuple(c for c in list(self._CAMPOS) + list(self._ELEMENTOS_CONCRETO) if c not in valores)
        return ParametrosDiseno(valores, faltantes, ruta_pdf)

    def _texto(self, ruta: str) -> str:
        with pymupdf.open(ruta) as doc:
            paginas = [doc[i].get_text() for i in range(min(self._paginas_max, len(doc)))]
        return " ".join(" ".join(paginas).split())

    def _concretos(self, texto: str) -> dict[str, str]:
        inicio = re.search(r"CONCRETOS\s+f.c \(Mpa\)", texto)
        if not inicio:
            return {}
        tramo = texto[inicio.end(): inicio.end() + 600]
        fin = tramo.find("El concreto")
        tramo = tramo[: fin if fin > 0 else len(tramo)]
        valores = {}
        for campo, patron in self._ELEMENTOS_CONCRETO.items():
            m = re.search(r"[A-Z ]*" + patron + r"[A-Z ]*?\s+(\d{2,3})\s+\d{4}", tramo)
            if m:
                valores[campo] = m.group(1)
        return valores
