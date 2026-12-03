from __future__ import annotations

from planos.api.esquemas.numeracion_esquema import NumeracionEsquema
from planos.api.esquemas.placa_esquema import PlacaEsquema
from planos.api.esquemas.rotulo_esquema import RotuloEsquema
from planos.core.modelos.analisis_proyecto import AnalisisProyecto
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.numeracion_ejes import NumeracionEjes
from planos.core.modelos.parametros_placa import ParametrosPlaca
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion


class TraductorEsquemas:
    """Convierte entre los esquemas de la API y los modelos del dominio."""

    def datos(self, r: RotuloEsquema) -> DatosProyecto:
        return DatosProyecto(
            codigo=r.codigo,
            lineas_proyecto=tuple(l.strip() for l in r.lineas_proyecto if l.strip()),
            anio=r.anio,
            version=r.version,
            disenador=r.disenador.strip(),
            matricula_disenador=r.matricula_disenador.strip(),
            geotecnista=r.geotecnista.strip(),
            matricula_geotecnista=r.matricula_geotecnista.strip(),
            extras={"nivel_cimentacion": r.nivel_cimentacion.strip()},
        )

    def numeracion(self, n: NumeracionEsquema) -> NumeracionEjes:
        return NumeracionEjes(Orientacion(n.letras_en), SentidoNumeracion(n.sentido_x), SentidoNumeracion(n.sentido_y))

    def placas(self, lista: list[PlacaEsquema]) -> dict[str, ParametrosPlaca]:
        return {
            p.nivel: ParametrosPlaca(p.nivel, p.ancho_vigueta, p.altura_placa, p.separacion_ejes, Orientacion(p.orientacion))
            for p in lista
        }

    def analisis(self, a: AnalisisProyecto) -> dict:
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
            "avisos": a.avisos,
            "analista": self.dictamen(a.dictamen),
        }

    @staticmethod
    def dictamen(d) -> dict | None:
        if d is None:
            return None
        return {
            "resumen": d.resumen,
            "con_ia": d.con_ia,
            "modelo": d.modelo,
            "nota": d.nota,
            "observaciones": d.observaciones,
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
