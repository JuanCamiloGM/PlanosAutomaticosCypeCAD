from __future__ import annotations

from datetime import date

from planos.core.modelos.analisis_proyecto import AnalisisProyecto


class PlantillaSolicitud:
    """Arma un borrador de solicitud a partir del análisis y dice qué falta preguntar.

    Lo que se sabe se llena (código, placas desde la tabla de losa de CYPE, recomendaciones de
    las decisiones, datos fijos del rótulo de config/local.yaml). Lo que es del usuario queda
    vacío y se lista en `pendientes`: la numeración de ejes nunca se llena sola.
    """

    def __init__(self, rotulo_fijo: dict[str, str]) -> None:
        self._rotulo = rotulo_fijo

    def construir(self, a: AnalisisProyecto) -> dict:
        sugeridas = {o.nivel: o.orientacion for o in (a.dictamen.orientaciones if a.dictamen else [])}
        placas = []
        for n in a.niveles:
            losa = a.losas.get(n)
            if losa is None or None in (losa.ancho_nervio, losa.altura_total, losa.intereje):
                continue
            orientacion = sugeridas.get(n)
            placas.append({
                "nivel": n,
                "ancho_vigueta": losa.ancho_nervio,
                "altura_placa": losa.altura_total,
                "separacion_ejes": losa.intereje,
                "orientacion": orientacion if orientacion in ("vertical", "horizontal") else None,
                "vacios": [],
            })
        return {
            "carpeta": a.proyecto.carpeta,
            "rotulo": {
                "codigo": a.proyecto.codigo,
                "lineas_proyecto": [],
                "anio": str(date.today().year),
                "version": "01",
                "disenador": self._rotulo.get("disenador", ""),
                "matricula_disenador": self._rotulo.get("matricula_disenador", ""),
                "geotecnista": self._rotulo.get("geotecnista", ""),
                "matricula_geotecnista": self._rotulo.get("matricula_geotecnista", ""),
                "nivel_cimentacion": "",
            },
            "numeracion": None,
            "placas": placas,
            "respuestas": {d.clave: d.recomendada for d in (a.dictamen.decisiones if a.dictamen else []) if d.recomendada},
        }

    def pendientes(self, a: AnalisisProyecto, borrador: dict) -> list[str]:
        r = borrador["rotulo"]
        faltan = [
            "Numeración de ejes (siempre se pregunta): qué familia lleva letras (ejes verticales o horizontales) "
            "y el sentido en X y en Y",
        ]
        if not r["lineas_proyecto"]:
            faltan.append("Líneas del proyecto para el rótulo (nombre, dirección, ciudad)")
        for campo, texto in (("disenador", "Diseñador y matrícula"), ("geotecnista", "Ingeniero geotecnista y matrícula (doble firma)")):
            if not r[campo]:
                faltan.append(texto)
        if not r["nivel_cimentacion"]:
            faltan.append("Nivel de cimentación para el título de la planta (opcional)")
        con_losa = {p["nivel"] for p in borrador["placas"]}
        for p in borrador["placas"]:
            if p["orientacion"] is None:
                faltan.append(f"Orientación de viguetas en {p['nivel']} (vertical u horizontal)")
        for clave, d in a.panos.items():
            if d["nivel"] in con_losa:
                faltan.append(
                    f"Paños vacíos (escalera, huecos) en {d['nivel']}: ver la imagen 'paños numerados {d['nivel']} "
                    f"(marco {clave})' y anotar sus números en placas[].vacios ({d['cantidad']} paños)"
                )
        for n in a.niveles:
            if n not in con_losa:
                faltan.append(f"Placa aligerada de {n}: CYPE no trae la tabla de losa (confirmar si lleva y sus medidas)")
        for d in a.dictamen.decisiones if a.dictamen else []:
            faltan.append(f"Confirmar decisión '{d.clave}': {d.pregunta}")
        return faltan
