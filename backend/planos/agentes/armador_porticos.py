from __future__ import annotations

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.ordenador_nombres import OrdenadorNombres
from planos.core.servicios.reubicador_etiqueta_portico import ReubicadorEtiquetaPortico
from planos.core.modelos.portico import Portico
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad


class ArmadorPorticos:
    """Lleva un pórtico de CYPE al dibujo de salida como un bloque rígido.

    Opcionalmente refleja el croquis (contorno de viga y nudos) para que las columnas queden
    hacia arriba, y mueve la etiqueta "Pórtico N" junto al primer eje.
    """

    def __init__(self, ctx: ContextoEjecucion) -> None:
        self._ctx = ctx
        cype = ctx.configuracion.cype
        self._cype = cype
        self._reubicador = ReubicadorEtiquetaPortico(cype.capa_portico, cype.capa_circulo_columna_alzado)
        self._orden = OrdenadorNombres()

    def armar(
        self, fuente: IDocumentoDibujo, portico: Portico, tipo: TipoBloque, marco_clave: str, reflejar_croquis: bool
    ) -> tuple[Bloque, list[str]]:
        avisos: list[str] = []
        sal = self._ctx.salida
        caja = fuente.caja_de(portico.ids)
        x0 = self._ctx.nueva_zona_trabajo(caja.ancho)
        t = Transformacion.traslacion(x0 - caja.xmin, -caja.ymin)
        nuevos = sal.importar(fuente, list(portico.ids), t)
        if reflejar_croquis:
            avisos += self._reflejar(nuevos, portico.etiqueta)
        problema = self._reubicador.reubicar(sal, nuevos)
        if problema:
            avisos.append(f"{portico.etiqueta}: {problema}")
        numeros = [n for n in (self._orden.numero_de_viga(v) for v in portico.vigas) if n is not None]
        pisos = [p for p in (self._orden.piso_de_viga(v) for v in portico.vigas) if p is not None]
        piso = min(pisos) if pisos else 99
        caja_bloque = sal.caja_de(nuevos)
        ancla = self._ancla(nuevos, caja_bloque.ymax) if caja_bloque else 0.0
        bloque = Bloque(
            id=f"{tipo.value}_{marco_clave}_{portico.etiqueta}",
            tipo=tipo,
            ids=nuevos,
            caja=sal.caja_de(nuevos),
            etiqueta=f"{portico.etiqueta} ({', '.join(portico.vigas)})",
            orden=(piso, min(numeros) if numeros else 10**6),
            piso=piso,
            marco_origen=marco_clave,
            transformacion=t,
            grupo=f"piso{piso}",
            ancla=ancla,
        )
        return bloque, avisos

    def _ancla(self, ids: list[str], y_superior: float) -> float:
        """Distancia desde el borde superior del pórtico hasta el eje de su viga."""
        capas = (self._cype.capa_contorno_viga_alzado, self._cype.capa_contorno_viga_acero)
        lineas = [e for e in self._ctx.salida.entidades(ids=ids, capas=capas) if e.caja and e.caja.alto < 1e-6]
        if not lineas:
            return 0.0
        eje = (min(e.caja.ymin for e in lineas) + max(e.caja.ymax for e in lineas)) / 2
        return y_superior - eje

    def _reflejar(self, ids: list[str], etiqueta: str) -> list[str]:
        sal = self._ctx.salida
        ents = sal.entidades(ids=ids)
        contorno = [
            e for e in ents
            if e.capa == self._cype.capa_contorno_viga_alzado and e.tipo is TipoEntidad.LINEA and e.caja
            and e.caja.alto < 1e-6
        ]
        if not contorno:
            return [f"{etiqueta}: no se encontró el contorno de la viga; el croquis no se reflejó"]
        ymin = min(e.caja.ymin for e in contorno)
        ymax = max(e.caja.ymax for e in contorno)
        eje = (ymin + ymax) / 2
        croquis = [e for e in ents if e.capa in self._cype.capas_croquis_alzado]
        nudos = [e for e in croquis if e.capa != self._cype.capa_contorno_viga_alzado and e.caja]
        abajo = sum(1 for e in nudos if e.caja.centro.y < eje - 1e-6)
        arriba = sum(1 for e in nudos if e.caja.centro.y > eje + 1e-6)
        if abajo <= arriba:
            return [f"{etiqueta}: las columnas ya miran hacia arriba; el croquis no se reflejó"]
        sal.transformar([e.id for e in croquis], Transformacion.espejo_horizontal(eje))
        return []
