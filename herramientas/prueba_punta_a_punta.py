"""Prueba de punta a punta con proyectos reales, por la misma línea de comandos que usa Claude.

Uso:
    python herramientas/prueba_punta_a_punta.py --salida <carpeta> 0377 0386 ...

Por cada proyecto verifica, de verdad y sin simular nada:
  1. `analizar` responde y pide la numeración de ejes (nunca la supone).
  2. `generar` sin numeración se rechaza.
  3. `generar` con datos de prueba termina: integridad OK, sin críticos, hojas E1..En
     consecutivas, doble firma en toda hoja con cimentación, DWG y DXF escritos.
  4. Ninguna regla de severidad error del catálogo (config/catalogos/reglas.yaml) falla.
  5. `renderizar` dibuja la hoja 1 del DWG generado.
  6. La carpeta del proyecto (DWG de CYPE, entregas, memoria) queda intacta: mismos archivos,
     mismo tamaño y fecha antes y después.
Los planos de prueba se escriben en --salida, nunca en la carpeta del proyecto.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(RAIZ, "planos_cli.py")
PALABRAS_CIMENTACION = ("CIMENTACION", "ZAPATA", "COLUMNA")


class PruebaPuntaAPunta:
    """Corre y verifica un proyecto. Cada verificación fallida queda como un error con texto claro."""

    def __init__(self, salida: str, tiempo_max_s: int) -> None:
        self._salida = salida
        self._tiempo = tiempo_max_s

    def correr(self, codigo: str) -> dict:
        r = {"proyecto": codigo, "errores": [], "avisos": [], "tiempos_s": {}}
        dir_p = os.path.join(self._salida, codigo)
        os.makedirs(dir_p, exist_ok=True)
        proyectos = self._cli(r, "proyectos", ["proyectos", codigo])
        if not proyectos:
            return r
        if len(proyectos["proyectos"]) != 1:
            r["errores"].append(f"Se esperaba 1 carpeta para {codigo}: {proyectos['proyectos']}")
            return r
        carpeta = proyectos["proyectos"][0]
        r["carpeta"] = carpeta
        antes = self._huella(carpeta)

        borrador = os.path.join(dir_p, "borrador.json")
        an = self._cli(r, "analizar", ["analizar", carpeta, "--imagenes", os.path.join(dir_p, "img"), "--borrador", borrador])
        if an:
            self._verificar_analisis(r, an)
            self._verificar_rechazo_sin_numeracion(r, an["solicitud_borrador"], dir_p)
            solicitud = self._solicitud_prueba(an["solicitud_borrador"], dir_p)
            gen = self._cli(r, "generar", ["generar", "--solicitud", solicitud, "--salida", os.path.join(dir_p, "planos")])
            if gen:
                self._verificar_generacion(r, gen, carpeta)
                dwg = next((a for a in gen["archivos"] if a.lower().endswith(".dwg")), None)
                if dwg:
                    vista = self._cli(r, "renderizar", ["renderizar", dwg, "--salida", os.path.join(dir_p, "vista"), "--hojas", "1"])
                    if vista and not os.path.isfile(vista["imagenes"][0]["ruta"]):
                        r["errores"].append("renderizar no dejó la imagen de la hoja 1")

        despues = self._huella(carpeta)
        if antes != despues:
            cambios = sorted(set(antes.items()) ^ set(despues.items()))
            r["errores"].append(f"LA CARPETA DEL PROYECTO CAMBIÓ: {cambios[:5]}")
        r["ok"] = not r["errores"]
        return r

    def _cli(self, r: dict, paso: str, args: list[str], debe_fallar: bool = False) -> dict | None:
        inicio = time.perf_counter()
        try:
            proc = subprocess.run(
                [sys.executable, "-I", CLI, *args], capture_output=True, timeout=self._tiempo,
                encoding="utf-8", errors="replace",
            )
        except subprocess.TimeoutExpired:
            r["errores"].append(f"{paso}: superó {self._tiempo} s")
            return None
        r["tiempos_s"][paso] = round(time.perf_counter() - inicio, 1)
        try:
            datos = json.loads(proc.stdout)
        except json.JSONDecodeError:
            r["errores"].append(f"{paso}: la salida no es JSON (código {proc.returncode}): {proc.stderr[-500:]}")
            return None
        if debe_fallar:
            return datos
        if proc.returncode != 0 or not datos.get("ok"):
            r["errores"].append(f"{paso}: {datos.get('error')} {datos.get('errores', '')}")
            return None
        return datos

    @staticmethod
    def _verificar_analisis(r: dict, an: dict) -> None:
        if not an["niveles"]:
            r["avisos"].append("analizar no encontró niveles de planta")
        if not any("Numeración de ejes" in p for p in an["pendientes_usuario"]):
            r["errores"].append("analizar no pidió la numeración de ejes")
        if an["solicitud_borrador"]["numeracion"] is not None:
            r["errores"].append("el borrador trae numeración de ejes supuesta")
        r["niveles"] = len(an["niveles"])
        r["decisiones"] = len((an.get("analista") or {}).get("decisiones", []))
        r["imagenes_analisis"] = len((an.get("analista") or {}).get("imagenes", []))

    def _verificar_rechazo_sin_numeracion(self, r: dict, borrador: dict, dir_p: str) -> None:
        ruta = os.path.join(dir_p, "sin_numeracion.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump({**borrador, "rotulo": {**borrador["rotulo"], "lineas_proyecto": ["PRUEBA"]}}, f, ensure_ascii=False)
        datos = self._cli(r, "generar_sin_numeracion", ["generar", "--solicitud", ruta, "--salida", os.path.join(dir_p, "no")], True)
        if datos is None:
            return
        if datos.get("ok") or not any("numeracion" in e for e in datos.get("errores", [])):
            r["errores"].append("generar aceptó una solicitud sin numeración de ejes")
        if os.path.exists(os.path.join(dir_p, "no")):
            r["errores"].append("una solicitud rechazada dejó archivos")

    @staticmethod
    def _solicitud_prueba(borrador: dict, dir_p: str) -> str:
        s = json.loads(json.dumps(borrador))
        s["rotulo"].update(
            lineas_proyecto=["PRUEBA AUTOMATICA", "NO ENTREGAR"],
            disenador=s["rotulo"]["disenador"] or "ING. PRUEBA",
            matricula_disenador=s["rotulo"]["matricula_disenador"] or "00000",
            geotecnista=s["rotulo"]["geotecnista"] or "ING. GEOTECNIA PRUEBA",
            matricula_geotecnista=s["rotulo"]["matricula_geotecnista"] or "00000",
        )
        s["numeracion"] = {"letras_en": "vertical", "sentido_x": "creciente", "sentido_y": "decreciente"}
        for p in s["placas"]:
            p["orientacion"] = p["orientacion"] or "vertical"
        ruta = os.path.join(dir_p, "solicitud.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False, indent=1)
        return ruta

    @staticmethod
    def _verificar_generacion(r: dict, gen: dict, carpeta: str) -> None:
        r["integridad_ok"] = gen["integridad_ok"]
        r["entregable"] = gen.get("entregable")
        r["reglas_fallan"] = [f"{x['id']} ({x['severidad']}): {'; '.join(x['detalles'][:3])}" for x in gen.get("reglas_fallan", [])]
        for x in gen.get("reglas_fallan", []):
            destino = r["errores"] if x["severidad"] == "error" else r["avisos"]
            destino.append(f"REGLA {x['id']} {x['titulo']}: {'; '.join(x['detalles'][:3])}")
        if not gen.get("reglas_cumplen"):
            r["errores"].append("El inspector de reglas no corrió")
        r["total_errores"] = gen["total_errores"]
        r["total_avisos"] = gen["total_avisos"]
        r["hojas"] = len(gen["hojas"])
        if not gen["integridad_ok"]:
            r["errores"].append("INTEGRIDAD: el revisor encontró diferencias con CYPE")
        for a in gen["agentes"]:
            for h in a["hallazgos"]:
                if h["severidad"] == "critico":
                    r["errores"].append(f"crítico en {a['agente']}: {h['mensaje']}")
                elif h["severidad"] == "error":
                    r["avisos"].append(f"error en {a['agente']}: {h['mensaje']}")
        nombres = [h["nombre"] for h in gen["hojas"]]
        if not nombres:
            r["errores"].append("no se generó ninguna hoja")
        if nombres != [f"E{i}" for i in range(1, len(nombres) + 1)]:
            r["errores"].append(f"numeración de hojas no consecutiva: {nombres}")
        for h in gen["hojas"]:
            texto = " ".join(h["contenido"]).upper()
            if any(p in texto for p in PALABRAS_CIMENTACION) and not h["doble_firma"]:
                r["errores"].append(f"{h['nombre']} tiene cimentación y no lleva doble firma")
        for ext in (".dwg", ".dxf"):
            ruta = next((a for a in gen["archivos"] if a.lower().endswith(ext)), None)
            if not ruta or not os.path.isfile(ruta):
                r["errores"].append(f"no se escribió el {ext}")
            elif os.path.normcase(os.path.abspath(ruta)).startswith(os.path.normcase(os.path.abspath(carpeta))):
                r["errores"].append(f"se escribió dentro de la carpeta del proyecto: {ruta}")
            elif ext == ".dxf":
                vacias = PruebaPuntaAPunta._capas_sin_uso(ruta)
                r["capas_sin_uso"] = vacias
                if vacias:
                    r["errores"].append(f"capas sin uso en el plano (basura): {vacias[:10]}")

    @staticmethod
    def _capas_sin_uso(ruta_dxf: str) -> list[str]:
        import ezdxf  # solo esta verificación lee el DXF directamente

        doc = ezdxf.readfile(ruta_dxf)
        usadas = {e.dxf.layer for e in doc.modelspace()} | {e.dxf.layer for b in doc.blocks for e in b}
        return sorted(c.dxf.name for c in doc.layers if c.dxf.name not in usadas and c.dxf.name not in ("0", "Defpoints"))

    @staticmethod
    def _huella(carpeta: str) -> dict[str, tuple[int, int]]:
        huella = {}
        for base, _, archivos in os.walk(carpeta):
            for a in archivos:
                ruta = os.path.join(base, a)
                try:
                    st = os.stat(ruta)
                except OSError:
                    continue
                huella[os.path.relpath(ruta, carpeta)] = (st.st_size, int(st.st_mtime))
        return huella


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("codigos", nargs="+", help="Códigos de proyecto, p. ej. 0377 0386")
    parser.add_argument("--salida", required=True, help="Carpeta para los resultados de la prueba")
    parser.add_argument("--tiempo-max", type=int, default=1800, help="Segundos máximos por comando")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    prueba = PruebaPuntaAPunta(os.path.abspath(args.salida), args.tiempo_max)
    resultados = []
    for codigo in args.codigos:
        r = prueba.correr(codigo)
        resultados.append(r)
        estado = "OK" if r["ok"] else f"FALLA ({len(r['errores'])})"
        print(f"== {codigo}: {estado} | hojas {r.get('hojas')} | integridad {r.get('integridad_ok')} | {r['tiempos_s']}", flush=True)
        for e in r["errores"]:
            print(f"   !! {e}", flush=True)
        with open(os.path.join(args.salida, "resumen.json"), "w", encoding="utf-8") as f:
            json.dump(resultados, f, ensure_ascii=False, indent=2)
    fallas = sum(1 for r in resultados if not r["ok"])
    print(f"== Total: {len(resultados) - fallas} OK, {fallas} con fallas")
    return 1 if fallas else 0


if __name__ == "__main__":
    sys.exit(main())
