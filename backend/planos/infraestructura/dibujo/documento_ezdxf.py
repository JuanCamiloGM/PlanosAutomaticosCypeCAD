from __future__ import annotations

from collections.abc import Iterable

import ezdxf
from ezdxf.addons import Importer
from ezdxf.lldxf import const
from ezdxf.document import Drawing
from ezdxf.enums import MTextEntityAlignment, TextEntityAlignment

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.caja import Caja
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.def_estilo_cota import DefEstiloCota
from planos.core.modelos.def_estilo_texto import DefEstiloTexto
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.modelos.registro_traza import RegistroTraza
from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.origen_entidad import OrigenEntidad
from planos.infraestructura.dibujo.catalogo_tipos_linea import CatalogoTiposLinea
from planos.infraestructura.dibujo.convertidor_entidad_ezdxf import ConvertidorEntidadEzdxf
from planos.infraestructura.dibujo.matriz_ezdxf import MatrizEzdxf


class DocumentoEzdxf(IDocumentoDibujo):
    """Implementación de IDocumentoDibujo sobre ezdxf.

    Un documento abierto desde un DWG de CYPE es de solo lectura. El documento de salida
    registra la trazabilidad de cada entidad (de qué fuente viene o qué agente la creó).
    """

    _TIPOS_SIN_ESPEJO = {"TEXT", "MTEXT", "DIMENSION", "INSERT", "HATCH"}

    def __init__(self, doc: Drawing, nombre: str, solo_lectura: bool) -> None:
        self._doc = doc
        self._nombre = nombre
        self._solo_lectura = solo_lectura
        self._msp = doc.modelspace()
        self._conv = ConvertidorEntidadEzdxf()
        self._matriz = MatrizEzdxf()
        self._trazas: dict[str, RegistroTraza] = {}
        self._importadores: dict[str, Importer] = {}
        self._cache: dict[str, EntidadDibujo] | None = None
        self._no_importadas: list[str] = []
        self._paso = ""
        self._diario: list[tuple] = []

    # ------------------------------------------------------------------ lectura
    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def drawing(self) -> Drawing:
        """Acceso al documento ezdxf (solo para otros adaptadores de infraestructura)."""
        return self._doc

    def entidades(
        self,
        capas: Iterable[str] | None = None,
        caja: Caja | None = None,
        ids: Iterable[str] | None = None,
    ) -> list[EntidadDibujo]:
        todas = self._todas()
        if ids is not None:
            lista = [todas[i] for i in ids if i in todas]
        else:
            lista = list(todas.values())
        if capas is not None:
            conjunto = set(capas)
            lista = [e for e in lista if e.capa in conjunto]
        if caja is not None:
            lista = [e for e in lista if e.caja is not None and caja.contiene_punto(e.caja.centro)]
        return lista

    def caja_de(self, ids: Iterable[str]) -> Caja | None:
        cajas = [e.caja for e in self.entidades(ids=ids) if e.caja is not None]
        return Caja.union(cajas) if cajas else None

    def capas_presentes(self) -> set[str]:
        return {e.capa for e in self._todas().values()}

    def _todas(self) -> dict[str, EntidadDibujo]:
        if self._cache is None:
            self._cache = {e.dxf.handle: self._conv.convertir(e) for e in self._msp}
        return self._cache

    def _actualizar(self, handles: Iterable[str]) -> None:
        """Refresca en la caché solo las entidades tocadas (evita reconvertir todo el dibujo)."""
        if self._cache is None:
            return
        db = self._doc.entitydb
        for h in handles:
            e = db.get(h)
            if e is None or not e.is_alive:
                self._cache.pop(h, None)
            else:
                self._cache[h] = self._conv.convertir(e)

    def _exigir_escritura(self) -> None:
        if self._solo_lectura:
            raise PermissionError(f"'{self._nombre}' es un DWG de CYPE: es de solo lectura")

    # ------------------------------------------------------------------ recursos
    def asegurar_capa(self, capa: DefCapa) -> None:
        self._exigir_escritura()
        if capa.nombre in self._doc.layers:
            return
        if capa.tipo_linea not in self._doc.linetypes:
            definicion = CatalogoTiposLinea().definicion(capa.tipo_linea)
            if definicion is None:
                raise ValueError(f"El tipo de línea '{capa.tipo_linea}' no existe ni está en el catálogo")
            descripcion, patron = definicion
            self._doc.linetypes.add(capa.tipo_linea, pattern=patron, description=descripcion)
        atributos = {"color": capa.color, "linetype": capa.tipo_linea}
        if capa.grosor_mm is not None:
            atributos["lineweight"] = int(round(capa.grosor_mm * 100))
        nueva = self._doc.layers.add(capa.nombre, **{k: v for k, v in atributos.items() if k != "lineweight"})
        if "lineweight" in atributos:
            nueva.dxf.lineweight = atributos["lineweight"]
        if capa.no_imprimir:
            nueva.dxf.plot = 0

    def asegurar_estilo_texto(self, estilo: DefEstiloTexto) -> None:
        self._exigir_escritura()
        if estilo.nombre in self._doc.styles:
            return
        nuevo = self._doc.styles.add(estilo.nombre, font=estilo.fuente)
        nuevo.dxf.width = estilo.factor_ancho
        nuevo.dxf.height = estilo.altura

    def asegurar_estilo_cota(self, estilo: DefEstiloCota) -> None:
        self._exigir_escritura()
        if estilo.nombre in self._doc.dimstyles:
            return
        variables = {k: v for k, v in estilo.variables.items() if k != "dimblk"}
        ds = self._doc.dimstyles.new(estilo.nombre, dxfattribs={"dimtxsty": estilo.estilo_texto, **variables})
        flecha = str(estilo.variables.get("dimblk", "")).strip("_").upper()
        if flecha:
            ds.set_arrows(blk=flecha)

    # ------------------------------------------------------------------ importación
    def importar(
        self, origen: IDocumentoDibujo, ids: Iterable[str], transformacion: Transformacion
    ) -> list[str]:
        self._exigir_escritura()
        if not transformacion.es_rigida:
            raise ValueError("Solo se admiten transformaciones rígidas al importar")
        if not isinstance(origen, DocumentoEzdxf):
            raise TypeError("El origen debe ser un DocumentoEzdxf")
        importador = self._importadores.get(origen.nombre)
        if importador is None:
            importador = Importer(origen.drawing, self._doc)
            self._importadores[origen.nombre] = importador
        matriz = self._matriz.convertir(transformacion)
        nuevos: list[str] = []
        db = origen.drawing.entitydb
        for handle in ids:
            entidad = db.get(handle)
            if entidad is None:
                raise KeyError(f"La entidad {handle} no existe en {origen.nombre}")
            antes = len(self._msp)
            importador.import_entity(entidad, self._msp)
            if len(self._msp) != antes + 1:
                self._no_importadas.append(f"{origen.nombre}:{handle} ({entidad.dxftype()})")
                continue
            nueva = self._msp[-1]
            if nueva.dxftype() == "DIMENSION":
                # La cota llega sin su dibujo (AutoCAD la rehace con otro aspecto): se conserva el de CYPE.
                nueva.post_bind_hook()
            if transformacion.es_espejo and nueva.dxftype() in self._TIPOS_SIN_ESPEJO:
                raise ValueError(f"No se permite espejar {nueva.dxftype()} (se volvería ilegible)")
            if transformacion != Transformacion.identidad():
                nueva.transform(matriz)
            self._trazas[nueva.dxf.handle] = RegistroTraza(
                nueva.dxf.handle, OrigenEntidad.CYPE, origen.nombre, origen.nombre, handle, transformacion,
                paso=self._paso,
            )
            nuevos.append(nueva.dxf.handle)
        self._diario.append((self._paso, "crear", list(nuevos)))
        self._actualizar(nuevos)
        return nuevos

    def transformar(self, ids: Iterable[str], transformacion: Transformacion) -> None:
        self._exigir_escritura()
        ids = list(ids)
        if not transformacion.es_rigida:
            raise ValueError("Solo se admiten transformaciones rígidas (mover o espejo)")
        self._transformar(ids, transformacion)
        self._diario.append((self._paso, "transformar", ids, transformacion))

    def _transformar(self, ids: list[str], transformacion: Transformacion) -> None:
        matriz = self._matriz.convertir(transformacion)
        db = self._doc.entitydb
        for handle in ids:
            e = db.get(handle)
            if e is None or handle not in self._trazas:
                raise KeyError(f"La entidad {handle} no pertenece al dibujo de salida")
            if transformacion.es_espejo and e.dxftype() in self._TIPOS_SIN_ESPEJO:
                raise ValueError(f"No se permite espejar {e.dxftype()} (se volvería ilegible)")
            e.transform(matriz)
            t = self._trazas[handle]
            self._trazas[handle] = RegistroTraza(
                t.id_salida, t.origen, t.autor, t.fuente, t.id_origen, t.transformacion.luego(transformacion),
                t.estirada, t.paso,
            )
        self._actualizar(ids)

    # ------------------------------------------------------------------ estiramiento y pasos
    def estirar_vertical(
        self, ids_mover: Iterable[str], ids_elasticos: Iterable[str], y_corte: float, dy: float
    ) -> None:
        self._exigir_escritura()
        mover, elasticos = list(ids_mover), list(ids_elasticos)
        if set(mover) & set(elasticos):
            raise ValueError("Una entidad no puede moverse y estirarse a la vez")
        db = self._doc.entitydb
        for h in elasticos:
            e = db.get(h)
            if e is None or e.dxftype() != "LINE":
                raise ValueError(f"Solo se estiran líneas (entidad {h})")
            a, b = e.dxf.start, e.dxf.end
            if abs(a.x - b.x) > 1e-6:
                raise ValueError(f"Solo se estiran líneas verticales (entidad {h})")
            if not (min(a.y, b.y) < y_corte < max(a.y, b.y)):
                raise ValueError(f"La línea {h} no cruza el corte")
            if min(a.y, b.y) + dy >= max(a.y, b.y) - 1e-6:
                raise ValueError(f"El estiramiento dejaría la línea {h} sin largo")
        self._transformar(mover, Transformacion.traslacion(0.0, dy))
        extremos = {h: ("start" if db[h].dxf.start.y < y_corte else "end") for h in elasticos}
        self._mover_extremos(extremos, dy)
        self._diario.append((self._paso, "estirar", mover, extremos, dy))

    def _mover_extremos(self, extremos: dict[str, str], dy: float) -> None:
        db = self._doc.entitydb
        for h, atributo in extremos.items():
            e = db.get(h)
            v = e.dxf.get(atributo)
            e.dxf.set(atributo, (v.x, v.y + dy, v.z))
            t = self._trazas[h]
            self._trazas[h] = RegistroTraza(
                t.id_salida, t.origen, t.autor, t.fuente, t.id_origen, t.transformacion, True, t.paso
            )
        self._actualizar(list(extremos))

    def comenzar_paso(self, nombre: str) -> None:
        self._paso = nombre

    def revertir_paso(self, nombre: str) -> int:
        self._exigir_escritura()
        deshechas = 0
        for entrada in reversed([x for x in self._diario if x[0] == nombre]):
            tipo = entrada[1]
            if tipo == "crear":
                for h in entrada[2]:
                    e = self._doc.entitydb.get(h)
                    if e is not None and e.is_alive:
                        self._msp.delete_entity(e)
                    self._trazas.pop(h, None)
                    if self._cache is not None:
                        self._cache.pop(h, None)
            elif tipo == "transformar":
                vivos = [h for h in entrada[2] if h in self._trazas]
                self._transformar(vivos, entrada[3].inversa())
            elif tipo == "estirar":
                _, _, mover, extremos, dy = entrada
                self._transformar([h for h in mover if h in self._trazas], Transformacion.traslacion(0.0, -dy))
                self._mover_extremos({h: a for h, a in extremos.items() if h in self._trazas}, -dy)
            deshechas += 1
        self._diario = [x for x in self._diario if x[0] != nombre]
        return deshechas

    def eliminar_propias(self, ids: Iterable[str], autor: str) -> None:
        self._exigir_escritura()
        for handle in list(ids):
            t = self._trazas.get(handle)
            if t is None or t.origen is not OrigenEntidad.AGENTE or t.autor != autor:
                raise PermissionError(f"'{autor}' no puede borrar la entidad {handle}: no la creó")
            self._msp.delete_entity(self._doc.entitydb[handle])
            del self._trazas[handle]
            if self._cache is not None:
                self._cache.pop(handle, None)

    # ------------------------------------------------------------------ creación
    def _registrar(self, entidad, autor: str) -> str:
        self._trazas[entidad.dxf.handle] = RegistroTraza(entidad.dxf.handle, OrigenEntidad.AGENTE, autor, paso=self._paso)
        self._diario.append((self._paso, "crear", [entidad.dxf.handle]))
        self._actualizar([entidad.dxf.handle])
        return entidad.dxf.handle

    def _validar_capa(self, capa: str) -> None:
        if capa not in self._doc.layers:
            raise ValueError(f"La capa '{capa}' no está creada en el dibujo de salida")

    def agregar_linea(self, a: Punto, b: Punto, capa: str, autor: str) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        return self._registrar(self._msp.add_line((a.x, a.y), (b.x, b.y), dxfattribs={"layer": capa}), autor)

    def agregar_polilinea(self, puntos: list[Punto], capa: str, autor: str, cerrada: bool = False, ancho: float = 0.0) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        pl = self._msp.add_lwpolyline([(p.x, p.y) for p in puntos], close=cerrada, dxfattribs={"layer": capa})
        if ancho > 0:
            pl.dxf.const_width = ancho
        return self._registrar(pl, autor)

    def agregar_circulo(self, centro: Punto, radio: float, capa: str, autor: str) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        return self._registrar(self._msp.add_circle((centro.x, centro.y), radio, dxfattribs={"layer": capa}), autor)

    _ALINEACION_TEXTO = {
        AlineacionTexto.IZQUIERDA_ABAJO: TextEntityAlignment.LEFT,
        AlineacionTexto.CENTRO_ABAJO: TextEntityAlignment.CENTER,
        AlineacionTexto.CENTRO_MEDIO: TextEntityAlignment.MIDDLE_CENTER,
        AlineacionTexto.IZQUIERDA_MEDIO: TextEntityAlignment.MIDDLE_LEFT,
        AlineacionTexto.IZQUIERDA_ARRIBA: TextEntityAlignment.TOP_LEFT,
        AlineacionTexto.CENTRO_ARRIBA: TextEntityAlignment.TOP_CENTER,
    }
    _ALINEACION_MTEXTO = {
        AlineacionTexto.IZQUIERDA_ABAJO: MTextEntityAlignment.BOTTOM_LEFT,
        AlineacionTexto.CENTRO_ABAJO: MTextEntityAlignment.BOTTOM_CENTER,
        AlineacionTexto.CENTRO_MEDIO: MTextEntityAlignment.MIDDLE_CENTER,
        AlineacionTexto.IZQUIERDA_MEDIO: MTextEntityAlignment.MIDDLE_LEFT,
        AlineacionTexto.IZQUIERDA_ARRIBA: MTextEntityAlignment.TOP_LEFT,
        AlineacionTexto.CENTRO_ARRIBA: MTextEntityAlignment.TOP_CENTER,
    }

    def agregar_texto(
        self,
        texto: str,
        posicion: Punto,
        altura: float,
        estilo: str,
        capa: str,
        autor: str,
        alineacion: AlineacionTexto = AlineacionTexto.IZQUIERDA_ABAJO,
        rotacion: float = 0.0,
    ) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        t = self._msp.add_text(
            texto, height=altura, rotation=rotacion, dxfattribs={"layer": capa, "style": estilo}
        )
        t.set_placement((posicion.x, posicion.y), align=self._ALINEACION_TEXTO[alineacion])
        return self._registrar(t, autor)

    def agregar_mtexto(
        self,
        texto: str,
        posicion: Punto,
        altura: float,
        estilo: str,
        capa: str,
        autor: str,
        alineacion: AlineacionTexto = AlineacionTexto.IZQUIERDA_ARRIBA,
        ancho: float = 0.0,
        fondo: bool = False,
    ) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        atributos = {"layer": capa, "style": estilo, "char_height": altura}
        if ancho > 0:
            atributos["width"] = ancho
        m = self._msp.add_mtext(texto, dxfattribs=atributos)
        m.set_location((posicion.x, posicion.y), attachment_point=self._ALINEACION_MTEXTO[alineacion])
        if fondo:
            m.set_bg_color("canvas", scale=1.2)
        return self._registrar(m, autor)

    def agregar_achurado(self, contorno: list[Punto], patron: str, escala: float, capa: str, autor: str) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        h = self._msp.add_hatch(dxfattribs={"layer": capa})
        if patron.upper() == "SOLID":
            h.set_solid_fill(color=const.BYLAYER)
        else:
            h.set_pattern_fill(patron, color=const.BYLAYER, scale=escala)
        h.paths.add_polyline_path([(p.x, p.y) for p in contorno], is_closed=True)
        return self._registrar(h, autor)

    def agregar_achurado_circular(
        self, centro: Punto, radio: float, patron: str, escala: float, capa: str, autor: str
    ) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        h = self._msp.add_hatch(dxfattribs={"layer": capa})
        if patron.upper() == "SOLID":
            h.set_solid_fill(color=const.BYLAYER)
        else:
            h.set_pattern_fill(patron, color=const.BYLAYER, scale=escala)
        camino = h.paths.add_edge_path()
        camino.add_arc((centro.x, centro.y), radio, 0, 360)
        return self._registrar(h, autor)

    def agregar_cota_lineal(
        self, p1: Punto, p2: Punto, ubicacion: Punto, angulo: float, estilo: str, capa: str, autor: str,
        texto_en: Punto | None = None,
    ) -> str:
        self._exigir_escritura()
        self._validar_capa(capa)
        if estilo not in self._doc.dimstyles:
            raise ValueError(f"El estilo de cota '{estilo}' no está creado")
        cota = self._msp.add_linear_dim(
            base=(ubicacion.x, ubicacion.y),
            p1=(p1.x, p1.y),
            p2=(p2.x, p2.y),
            angle=angulo,
            dimstyle=estilo,
            dxfattribs={"layer": capa},
        )
        if texto_en is not None:
            cota.set_location((texto_en.x, texto_en.y), leader=True, relative=False)
        cota.render()
        return self._registrar(cota.dimension, autor)

    # ------------------------------------------------------------------ salida
    def trazabilidad(self) -> list[RegistroTraza]:
        return list(self._trazas.values())

    def no_importadas(self) -> list[str]:
        return list(self._no_importadas)

    _CAPAS_FIJAS = ("0", "Defpoints")

    def aplicar_fuentes(self, estilos: Iterable[DefEstiloTexto]) -> list[str]:
        self._exigir_escritura()
        self._cerrar_importaciones()
        cambiados = []
        for e in estilos:
            if e.nombre in self._doc.styles and self._doc.styles.get(e.nombre).dxf.font.lower() != e.fuente.lower():
                self._doc.styles.get(e.nombre).dxf.font = e.fuente
                cambiados.append(e.nombre)
        return cambiados

    def propiedades_capas(self) -> dict[str, DefCapa]:
        return {
            c.dxf.name: DefCapa(
                c.dxf.name, int(c.dxf.color), c.dxf.linetype,
                None if c.dxf.lineweight < 0 else c.dxf.lineweight / 100, not bool(c.dxf.get("plot", 1)),
            )
            for c in self._doc.layers
        }

    def _cerrar_importaciones(self) -> None:
        """Termina las copias desde CYPE (trae bloques, estilos y capas que faltan). Debe ir antes
        de tocar las capas: al cerrar, la librería vuelve a escribir las capas con los datos de CYPE."""
        for imp in self._importadores.values():
            imp.finalize()
        self._importadores.clear()

    def aplicar_propiedades_capas(self, capas: Iterable[DefCapa]) -> list[str]:
        self._exigir_escritura()
        self._cerrar_importaciones()
        cambiadas = []
        for capa in capas:
            if capa.nombre not in self._doc.layers:
                continue
            capa_dxf = self._doc.layers.get(capa.nombre)
            antes = (capa_dxf.dxf.color, capa_dxf.dxf.linetype, capa_dxf.dxf.lineweight)
            capa_dxf.dxf.color = capa.color
            if capa.tipo_linea in self._doc.linetypes or self._agregar_tipo_linea(capa.tipo_linea):
                capa_dxf.dxf.linetype = capa.tipo_linea
            capa_dxf.dxf.lineweight = -3 if capa.grosor_mm is None else int(round(capa.grosor_mm * 100))
            capa_dxf.dxf.plot = 0 if capa.no_imprimir else 1
            if antes != (capa_dxf.dxf.color, capa_dxf.dxf.linetype, capa_dxf.dxf.lineweight):
                cambiadas.append(capa.nombre)
        return cambiadas

    def _agregar_tipo_linea(self, nombre: str) -> bool:
        definicion = CatalogoTiposLinea().definicion(nombre)
        if definicion is None:
            return False
        descripcion, patron = definicion
        self._doc.linetypes.add(nombre, pattern=patron, description=descripcion)
        return True

    def eliminar_capas_vacias(self) -> list[str]:
        self._exigir_escritura()
        self._cerrar_importaciones()  # los bloques importados también usan capas
        usadas = {e.dxf.layer for e in self._msp} | {e.dxf.layer for b in self._doc.blocks for e in b}
        vacias = sorted(
            c.dxf.name for c in self._doc.layers if c.dxf.name not in usadas and c.dxf.name not in self._CAPAS_FIJAS
        )
        for nombre in vacias:
            self._doc.layers.remove(nombre)
        return vacias

    def guardar(self, ruta: str) -> None:
        self._cerrar_importaciones()
        self._doc.saveas(ruta)

    @staticmethod
    def nuevo_drawing() -> Drawing:
        doc = ezdxf.new("R2018", setup=["linetypes"], units=4)
        doc.header["$MEASUREMENT"] = 1
        doc.header["$MIRRTEXT"] = 0
        doc.header["$LTSCALE"] = 1.0
        return doc
