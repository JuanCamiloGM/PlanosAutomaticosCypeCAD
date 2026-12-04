from __future__ import annotations

from planos.core.modelos.analisis_proyecto import AnalisisProyecto
from planos.core.modelos.dictamen_analista import DictamenAnalista


class SerializadorAnalisis:
    """Convierte el análisis de un proyecto en un diccionario simple (web y línea de comandos)."""

    def a_dict(self, a: AnalisisProyecto) -> dict:
        p = a.proyecto
        return {
            "carpeta": p.carpeta,
            "codigo": p.codigo,
            "nombre": p.nombre,
            "carpeta_modelo": p.carpeta_modelo,
            "dwgs": list(p.dwgs),
            "memoria": p.memoria_pdf,
            "fuentes": a.fuentes,
            "niveles": [
                {
                    "nivel": n,
                    "losa_cype": None if n not in a.losas else {
                        "ancho_vigueta": a.losas[n].ancho_nervio,
                        "separacion_ejes": a.losas[n].intereje,
                        "altura_placa": a.losas[n].altura_total,
                    },
                }
                for n in a.niveles
            ],
            "panos": [{"marco": k, **v} for k, v in a.panos.items()],
            "avisos": a.avisos,
            "analista": self.dictamen(a.dictamen),
        }

    @staticmethod
    def dictamen(d: DictamenAnalista | None) -> dict | None:
        if d is None:
            return None
        return {
            "resumen": d.resumen,
            "con_ia": d.con_ia,
            "modelo": d.modelo,
            "nota": d.nota,
            "observaciones": d.observaciones,
            "imagenes": [{"descripcion": desc, "ruta": ruta} for desc, ruta in d.evidencias],
            "orientaciones": [
                {"nivel": o.nivel, "orientacion": o.orientacion, "justificacion": o.justificacion} for o in d.orientaciones
            ],
            "decisiones": [
                {
                    "clave": x.clave,
                    "tipo": x.tipo.value,
                    "pregunta": x.pregunta,
                    "contexto": x.contexto,
                    "opciones": [{"id": o.id, "etiqueta": o.etiqueta} for o in x.opciones],
                    "recomendada": x.recomendada,
                    "justificacion": x.justificacion,
                    "origen": x.origen_recomendacion.value,
                    "confianza": x.confianza,
                }
                for x in d.decisiones
            ],
        }
