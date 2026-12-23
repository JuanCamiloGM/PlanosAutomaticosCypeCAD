from __future__ import annotations

from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.tipos.tipo_marco import TipoMarco


class SelectorFuentes:
    """Cuando CYPE exportó el mismo contenido en varios DWG (p. ej. ZAPATAS.DWG y EST.DWG),
    se usa el DWG modificado más recientemente. Devuelve los marcos elegidos y los avisos."""

    PREFIJO_CIMENTACION = "V-0"

    def elegir(self, fuentes: list[FuenteCype], tipo: TipoMarco) -> tuple[list[Marco], list[str]]:
        con_tipo = [f for f in fuentes if any(m.tipo is tipo for m in f.marcos)]
        if not con_tipo:
            return [], []
        if tipo in (TipoMarco.PLANTA_VCIM, TipoMarco.DESPIECE_VCIM):
            # Las vigas de cimentación se llaman V-0xx: si un DWG las trae así, ese manda sobre
            # otro exportado sin esa numeración, aunque sea más reciente.
            con_nombre = [f for f in con_tipo if all(
                v.startswith(self.PREFIJO_CIMENTACION) for m in f.marcos if m.tipo is tipo for v in m.nombres_vigas)]
            if con_nombre and len(con_nombre) < len(con_tipo):
                elegida = max(con_nombre, key=lambda f: f.fecha_modificacion)
                otras = ", ".join(f.nombre for f in con_tipo if f is not elegida)
                return [m for m in elegida.marcos if m.tipo is tipo], [
                    f"'{tipo.value}': se usó '{elegida.nombre}' porque trae las vigas como V-0xx (en {otras} tienen otros nombres)"]
        elegida = max(con_tipo, key=lambda f: f.fecha_modificacion)
        avisos = []
        if len(con_tipo) > 1:
            otras = ", ".join(f.nombre for f in con_tipo if f is not elegida)
            avisos.append(
                f"'{tipo.value}' aparece en varios DWG; se usó el más reciente '{elegida.nombre}' (también en: {otras})"
            )
        return [m for m in elegida.marcos if m.tipo is tipo], avisos

    def obsoletas(self, fuentes: list[FuenteCype]) -> tuple[set[str], list[str]]:
        """DWG de una versión anterior del modelo: tienen un nivel que también está en un DWG más
        reciente pero con otras vigas (otra numeración). No se deben mezclar con el reciente."""
        por_nivel: dict[str, list[tuple[FuenteCype, set[str]]]] = {}
        for f in fuentes:
            for m in f.marcos:
                if m.tipo is TipoMarco.PLANTA_PISO and m.titulo:
                    por_nivel.setdefault(m.titulo, []).append((f, set(m.nombres_vigas)))
        obsoletas: set[str] = set()
        avisos: list[str] = []
        for nivel, lista in por_nivel.items():
            nombres_fuente = {f.nombre for f, _ in lista}
            if len(nombres_fuente) < 2:
                continue
            reciente = max((f for f, _ in lista), key=lambda f: f.fecha_modificacion)
            vigas_recientes = set().union(*(v for f, v in lista if f is reciente))
            for f, vigas in lista:
                if f.fecha_modificacion < reciente.fecha_modificacion and len(vigas & vigas_recientes) < 0.5 * max(1, len(vigas)):
                    if f.nombre not in obsoletas:
                        avisos.append(
                            f"'{f.nombre}' parece una versión anterior del modelo (el nivel {nivel} tiene otras vigas "
                            f"que en '{reciente.nombre}'): no se usan sus plantas ni sus despieces de vigas"
                        )
                    obsoletas.add(f.nombre)
        return obsoletas, avisos

    def elegir_por_nombre(
        self, fuentes: list[FuenteCype], tipo: TipoMarco
    ) -> tuple[list[Marco], list[str]]:
        """Para plantas y despieces de vigas: cada marco se identifica por sus nombres de vigas;
        si dos marcos comparten vigas, gana el del DWG más reciente. Los DWG de una versión
        anterior del modelo se descartan completos."""
        obsoletas, avisos_obs = self.obsoletas(fuentes)
        fuentes = [f for f in fuentes if f.nombre not in obsoletas]
        fechas = {f.nombre: f.fecha_modificacion for f in fuentes}
        marcos = sorted(
            (m for f in fuentes for m in f.marcos if m.tipo is tipo),
            key=lambda m: -fechas[m.fuente],
        )
        elegidos: list[Marco] = []
        vistos: set[str] = set()
        avisos: list[str] = list(avisos_obs)
        for m in marcos:
            nombres = set(m.nombres_vigas)
            repetidos = nombres & vistos
            if nombres and repetidos == nombres:
                avisos.append(
                    f"Se descartó el marco {m.clave}: sus vigas ya están en un DWG más reciente"
                )
                continue
            if repetidos:
                avisos.append(
                    f"El marco {m.clave} repite {len(repetidos)} vigas de un DWG más reciente; se usan las más recientes"
                )
            elegidos.append(m)
            vistos |= nombres
        return elegidos, avisos
