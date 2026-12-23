from __future__ import annotations

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.despiece_exportado import DespieceExportado
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.servicios.ordenador_nombres import OrdenadorNombres
from planos.core.servicios.separador_columnas import SeparadorColumnas
from planos.core.tipos.tipo_marco import TipoMarco


class SelectorDespiecesColumna:
    """Un solo despiece por columna: si está en varios DWG se usa el más reciente. Es columna por
    columna y no por DWG completo, porque a veces se reexporta solo la que se corrigió."""

    def __init__(self, cype: ConfigCype) -> None:
        self._cype = cype
        self._separador = SeparadorColumnas(cype)

    def elegir(
        self, fuentes: list[FuenteCype], documentos: dict[str, IDocumentoDibujo]
    ) -> tuple[list[DespieceExportado], list[str], list[str]]:
        """Devuelve los despieces en orden de nombre, los avisos y los problemas."""
        elegidos: list[DespieceExportado] = []
        avisos: list[str] = []
        problemas: list[str] = []
        dueno: dict[str, str] = {}
        for fuente in sorted(fuentes, key=lambda f: -f.fecha_modificacion):
            for marco in (m for m in fuente.marcos if m.tipo is TipoMarco.COLUMNAS):
                ents = [e for e in documentos[fuente.nombre].entidades(ids=marco.ids) if not self._cype.es_mobiliario(e.capa)]
                if not any(self._cype.es_alzado_columna(e.capa) for e in ents):
                    avisos.append(f"{marco.clave}: es una sección suelta, sin alzado ni nombre de columna; no se usa")
                    continue
                despieces, fallas = self._separador.separar(ents)
                problemas += [f"{marco.clave}: {f}" for f in fallas]
                for d in despieces:
                    nuevos = tuple(n for n in d.nombres if n not in dueno)
                    repetidos = [n for n in d.nombres if n in dueno]
                    if repetidos:
                        avisos.append(f"{', '.join(repetidos)}: se usó el despiece más reciente ({dueno[repetidos[0]]}), no el de {marco.clave}")
                    if nuevos:
                        dueno |= {n: marco.clave for n in nuevos}
                        elegidos.append(DespieceExportado(fuente.nombre, marco.clave, d, nuevos))
        orden = OrdenadorNombres()
        return sorted(elegidos, key=lambda x: min(orden.clave(n) for n in x.nombres)), avisos, problemas
