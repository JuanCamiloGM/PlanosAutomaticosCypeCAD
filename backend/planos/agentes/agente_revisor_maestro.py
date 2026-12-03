from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.hoja import Hoja
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.lector_tabla_losa import LectorTablaLosa
from planos.core.servicios.verificador_integridad import VerificadorIntegridad
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteRevisorMaestro(AgenteBase):
    """Revisión final independiente de todo lo que hicieron los demás agentes.

    1. Integridad: cada entidad de CYPE se compara contra su DWG original.
    2. Nada fuera de las hojas ni bloques montados.
    3. Rótulos: código de ESTE proyecto, doble firma donde hay cimentación o columnas.
    4. Cuadro de especificaciones = memoria de cálculo.
    5. Placa aligerada = tabla de losa de CYPE.
    6. Completitud: zapatas vs despieces, vigas V-0xx vs sus despieces.
    """

    nombre = "revisor_maestro"
    descripcion = "Revisa integridad, reglas y contrasta contra la memoria de cálculo"

    MAX_DETALLE = 25

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        self._integridad(ctx, res)
        self._dentro_de_hojas(ctx, res)
        self._rotulos(ctx, res)
        self._cuadro(ctx, res)
        self._placas(ctx, res)
        self._completitud(ctx, res)
        return True

    def _integridad(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> None:
        informe = VerificadorIntegridad(capas_elasticas=ctx.configuracion.cype.capas_elasticas).verificar(
            ctx.salida, ctx.documentos_fuente, ctx.configuracion.capas
        )
        res.metricas["entidades_cype_verificadas"] = informe.entidades_cype_verificadas
        res.metricas["entidades_agentes_verificadas"] = informe.entidades_agentes_verificadas
        res.metricas["diferencias_integridad"] = len(informe.diferencias)
        if informe.ok:
            res.agregar(Severidad.INFO, f"Integridad OK: {informe.entidades_cype_verificadas} entidades de CYPE idénticas a su original")
        else:
            res.agregar(Severidad.CRITICO, f"INTEGRIDAD: {len(informe.diferencias)} diferencias con los DWG de CYPE",
                        "\n".join(informe.diferencias[: self.MAX_DETALLE]))
        for a in informe.advertencias:
            res.agregar(Severidad.AVISO, a)
        faltan = ctx.salida.no_importadas()
        if faltan:
            res.agregar(Severidad.ERROR, f"{len(faltan)} entidades de CYPE no se pudieron copiar", "\n".join(faltan[: self.MAX_DETALLE]))

    def _dentro_de_hojas(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> None:
        fuera = [
            e for e in ctx.salida.entidades()
            if e.caja is not None and not any(h.caja_papel.contiene_punto(e.caja.centro, 0.01) for h in ctx.hojas)
        ]
        if fuera:
            res.agregar(Severidad.ERROR, f"{len(fuera)} entidades quedaron fuera de las hojas")
        for hoja in ctx.hojas:
            bloques = [b for b in ctx.bloques if b.hoja == hoja.indice - 1 and b.ids]
            for i, a in enumerate(bloques):
                for b in bloques[i + 1:]:
                    if a.caja.se_solapa(b.caja, -0.01):
                        res.agregar(Severidad.ERROR, f"{hoja.nombre}: '{a.etiqueta}' se monta sobre '{b.etiqueta}'")

    def _textos_en(self, ctx: ContextoEjecucion, hoja: Hoja, capa: str) -> list[str]:
        return [
            e.texto_plano for e in ctx.salida.entidades(capas=[capa], caja=hoja.caja_papel) if e.tipo.es_texto
        ]

    def _rotulos(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> None:
        codigo = ctx.datos.codigo_rotulo
        if ctx.proyecto.codigo and not codigo.startswith(ctx.proyecto.codigo):
            res.agregar(Severidad.ERROR, f"El código del rótulo {codigo} no corresponde a la carpeta {ctx.proyecto.codigo}")
        for hoja in ctx.hojas:
            textos = self._textos_en(ctx, hoja, "ROTULO")
            if textos.count(codigo) != 1:
                res.agregar(Severidad.ERROR, f"{hoja.nombre}: el código {codigo} aparece {textos.count(codigo)} veces en el rótulo")
            otros = [t for t in textos if t.startswith("EST-") and t != codigo]
            if otros:
                res.agregar(Severidad.ERROR, f"{hoja.nombre}: hay códigos de otro proyecto en el rótulo: {otros}")
            tiene_geo = "GEOTECNISTA:" in textos
            if hoja.requiere_doble_firma and not tiene_geo:
                res.agregar(Severidad.ERROR, f"{hoja.nombre}: tiene cimentación y le falta la firma del geotecnista")
            if not hoja.requiere_doble_firma and tiene_geo:
                res.agregar(Severidad.AVISO, f"{hoja.nombre}: lleva casilla de geotecnista sin tener cimentación")
            if hoja.nombre not in textos:
                res.agregar(Severidad.ERROR, f"{hoja.nombre}: el rótulo no tiene el número de hoja")

    def _cuadro(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> None:
        cuadro = next(iter(ctx.bloques_de(TipoBloque.CUADRO_ESPECIFICACIONES)), None)
        if cuadro is None or not ctx.parametros_diseno:
            res.agregar(Severidad.AVISO, "No se pudo contrastar el cuadro con la memoria (falta uno de los dos)")
            return
        ordenadas = sorted(
            (e for e in ctx.salida.entidades(ids=cuadro.ids) if e.tipo.es_texto and e.puntos),
            key=lambda e: (-round(e.puntos[0].y, 3), e.puntos[0].x),
        )
        textos = [e.texto_plano for e in ordenadas]
        compacto = "".join("".join(textos).split())
        revisados, malos = 0, []
        for item in ctx.configuracion.cuadro["parametros"] + ctx.configuracion.cuadro["concreto"]:
            valor = ctx.parametros_diseno.valor(item["campo"])
            if valor is None:
                continue
            revisados += 1
            if valor not in textos and "".join(valor.split()) not in compacto:
                malos.append(f"{item['etiqueta']}: memoria '{valor}' no está en el cuadro")
        res.metricas["cuadro_valores_contrastados"] = revisados
        if malos:
            res.agregar(Severidad.ERROR, "El cuadro no coincide con la memoria de cálculo", "\n".join(malos))
        else:
            res.agregar(Severidad.INFO, f"Cuadro de especificaciones = memoria de cálculo ({revisados} valores contrastados)")

    def _placas(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> None:
        lector = LectorTablaLosa()
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO):
            params = ctx.placas.get(b.etiqueta)
            if params is None:
                continue
            fuente_n, _, _ = b.marco_origen.partition("#")
            marco = next(m for f in ctx.fuentes for m in f.marcos if m.clave == b.marco_origen)
            textos = [e.texto_plano for e in ctx.documentos_fuente[fuente_n].entidades(ids=marco.ids) if e.tipo.es_texto and e.capa.startswith("TAB_")]
            losa = lector.leer(b.etiqueta, textos)
            if losa is None:
                res.agregar(Severidad.INFO, f"{b.etiqueta}: CYPE no trae tabla de losa para contrastar la placa")
                continue
            dif = []
            for nombre, usado, cype in (("ancho de vigueta", params.ancho_vigueta, losa.ancho_nervio),
                                        ("separación entre ejes", params.separacion_ejes, losa.intereje),
                                        ("altura de placa", params.altura_placa, losa.altura_total)):
                if cype is not None and abs(usado - cype) > 0.001:
                    dif.append(f"{nombre}: usado {usado:.2f} m, CYPE {cype:.2f} m")
            if dif:
                res.agregar(Severidad.AVISO, f"{b.etiqueta}: la placa no coincide con la tabla de losa de CYPE", "; ".join(dif))
            else:
                res.agregar(Severidad.INFO, f"{b.etiqueta}: placa aligerada = tabla de losa de CYPE")

    def _completitud(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> None:
        planta = next(iter(ctx.bloques_de(TipoBloque.PLANTA_CIMENTACION)), None)
        if planta is not None:
            nombres_planta = {
                e.texto_plano.split(":")[0]
                for e in ctx.salida.entidades(ids=planta.ids, capas=[ctx.configuracion.cype.capa_nombre_viga])
                if e.tipo.es_texto and e.texto_plano.startswith("V-")
            }
            en_despiece = {
                v.strip() for b in ctx.bloques_de(TipoBloque.DESPIECE_VCIM)
                for v in b.etiqueta.split("(")[-1].rstrip(")").split(",")
            }
            faltan = sorted(nombres_planta - en_despiece)
            if faltan and ctx.bloques_de(TipoBloque.DESPIECE_VCIM):
                res.agregar(Severidad.AVISO, "Vigas de cimentación sin despiece", ", ".join(faltan))
            elif not ctx.bloques_de(TipoBloque.DESPIECE_VCIM):
                res.agregar(Severidad.AVISO, "FALTA el despiece de vigas de cimentación")
        res.metricas["hojas"] = len(ctx.hojas)
        res.metricas["zapatas"] = len(ctx.zapatas)
        res.metricas["despieces_zapata"] = len(ctx.bloques_de(TipoBloque.DESPIECE_ZAPATA))
        res.metricas["porticos_cimentacion"] = len(ctx.bloques_de(TipoBloque.DESPIECE_VCIM))
        res.metricas["porticos_pisos"] = len(ctx.bloques_de(TipoBloque.DESPIECE_VIGA))
        res.metricas["plantas"] = len(ctx.bloques_de(TipoBloque.PLANTA_PISO))
