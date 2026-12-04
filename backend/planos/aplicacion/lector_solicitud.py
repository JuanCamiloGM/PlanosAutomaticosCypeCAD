from __future__ import annotations

import re
from typing import Any

from planos.aplicacion.solicitud_invalida import SolicitudInvalida
from planos.aplicacion.solicitud_planos import SolicitudPlanos
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.numeracion_ejes import NumeracionEjes
from planos.core.modelos.parametros_placa import ParametrosPlaca
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion


class LectorSolicitud:
    """Convierte una solicitud en forma de diccionario (JSON de la API o de la línea de
    comandos) en el modelo del dominio. Junta todos los errores antes de rechazarla: nada se
    asume, en particular la numeración de ejes (siempre la decide el usuario)."""

    def leer(self, d: dict[str, Any]) -> SolicitudPlanos:
        errores: list[str] = []
        carpeta = str(d.get("carpeta") or "").strip()
        if not carpeta:
            errores.append("Falta 'carpeta' (carpeta del proyecto EST-XXXX)")
        datos = self._datos(d.get("rotulo") or {}, errores)
        numeracion = self._numeracion(d.get("numeracion"), errores)
        placas = self._placas(d.get("placas") or [], errores)
        respuestas = d.get("respuestas") or {}
        if not isinstance(respuestas, dict) or not all(isinstance(v, str) for v in respuestas.values()):
            errores.append("'respuestas' debe ser {clave_decision: id_opcion}")
            respuestas = {}
        if errores or datos is None or numeracion is None:
            raise SolicitudInvalida(errores)
        return SolicitudPlanos(
            carpeta, datos, numeracion, placas, {str(k): v for k, v in respuestas.items()},
            str(d.get("carpeta_salida") or "").strip(),
        )

    @staticmethod
    def _datos(r: dict, errores: list[str]) -> DatosProyecto | None:
        codigo = str(r.get("codigo") or "").strip()
        lineas = [str(x).strip() for x in (r.get("lineas_proyecto") or []) if str(x).strip()]
        anio = str(r.get("anio") or "").strip()
        n = len(errores)
        if not re.fullmatch(r"EST-\d{3,5}", codigo):
            errores.append(f"rotulo.codigo debe ser EST-XXXX (llegó '{codigo}')")
        if not 1 <= len(lineas) <= 6:
            errores.append("rotulo.lineas_proyecto debe tener de 1 a 6 líneas (nombre, dirección, ciudad...)")
        if not re.fullmatch(r"\d{4}", anio):
            errores.append(f"rotulo.anio debe tener 4 dígitos (llegó '{anio}')")
        if len(errores) > n:
            return None
        return DatosProyecto(
            codigo=codigo,
            lineas_proyecto=tuple(lineas),
            anio=anio,
            version=str(r.get("version") or "01").strip(),
            disenador=str(r.get("disenador") or "").strip(),
            matricula_disenador=str(r.get("matricula_disenador") or "").strip(),
            geotecnista=str(r.get("geotecnista") or "").strip(),
            matricula_geotecnista=str(r.get("matricula_geotecnista") or "").strip(),
            extras={"nivel_cimentacion": str(r.get("nivel_cimentacion") or "").strip()},
        )

    @staticmethod
    def _numeracion(n: Any, errores: list[str]) -> NumeracionEjes | None:
        if not isinstance(n, dict):
            errores.append("Falta 'numeracion' de ejes: se pregunta siempre al usuario (letras_en, sentido_x, sentido_y)")
            return None
        try:
            return NumeracionEjes(
                Orientacion(n.get("letras_en")),
                SentidoNumeracion(n.get("sentido_x")),
                SentidoNumeracion(n.get("sentido_y")),
            )
        except ValueError:
            errores.append(
                "numeracion inválida: letras_en = vertical|horizontal; sentido_x y sentido_y = creciente|decreciente"
            )
            return None

    @staticmethod
    def _placas(lista: Any, errores: list[str]) -> dict[str, ParametrosPlaca]:
        placas: dict[str, ParametrosPlaca] = {}
        if not isinstance(lista, list):
            errores.append("'placas' debe ser una lista")
            return placas
        for p in lista:
            nivel = str((p or {}).get("nivel") or "").strip()
            try:
                placa = ParametrosPlaca(
                    nivel,
                    float(p["ancho_vigueta"]),
                    float(p["altura_placa"]),
                    float(p["separacion_ejes"]),
                    Orientacion(p["orientacion"]),
                    tuple(int(n) for n in (p.get("vacios") or [])),
                )
            except (KeyError, TypeError, ValueError):
                errores.append(
                    f"placa '{nivel}': faltan datos o la orientación no es vertical|horizontal "
                    "(ancho_vigueta, altura_placa, separacion_ejes en metros)"
                )
                continue
            errores += [f"placa '{nivel}': {e}" for e in placa.validar()]
            if not nivel:
                errores.append("placa sin 'nivel'")
            elif nivel in placas:
                errores.append(f"placa '{nivel}' repetida")
            placas[nivel] = placa
        return placas
