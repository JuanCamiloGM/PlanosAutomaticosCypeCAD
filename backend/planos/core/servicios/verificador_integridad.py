from __future__ import annotations

from collections import Counter

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.informe_integridad import InformeIntegridad
from planos.core.modelos.punto import Punto
from planos.core.modelos.registro_traza import RegistroTraza
from planos.core.tipos.origen_entidad import OrigenEntidad


class VerificadorIntegridad:
    """Verificación independiente de la regla de integridad.

    Para cada entidad de CYPE en la salida vuelve a leer la entidad original en su DWG,
    le aplica la transformación registrada y exige: mismo tipo, misma capa, mismo texto
    (incluido el valor escrito de las cotas), mismo radio y misma geometría (tolerancia).
    Toda entidad creada por un agente debe estar en una capa que ese agente tiene permitida.
    """

    def __init__(self, tolerancia: float = 1e-4, capas_elasticas: tuple[str, ...] = ()) -> None:
        self._tol = tolerancia
        self._elasticas = capas_elasticas

    def verificar(
        self,
        salida: IDocumentoDibujo,
        fuentes: dict[str, IDocumentoDibujo],
        capas: dict[str, DefCapa],
    ) -> InformeIntegridad:
        informe = InformeIntegridad()
        trazas = {t.id_salida: t for t in salida.trazabilidad()}
        entidades = {e.id: e for e in salida.entidades()}
        sin_traza = [i for i in entidades if i not in trazas]
        if sin_traza:
            informe.diferencias.append(
                f"{len(sin_traza)} entidades del dibujo sin trazabilidad (origen desconocido)"
            )
        usos = Counter((t.fuente, t.id_origen) for t in trazas.values() if t.origen is OrigenEntidad.CYPE)
        repetidas = [k for k, n in usos.items() if n > 1]
        if repetidas:
            informe.advertencias.append(f"{len(repetidas)} entidades de CYPE aparecen más de una vez")

        por_fuente: dict[str, list[RegistroTraza]] = {}
        for t in trazas.values():
            if t.origen is OrigenEntidad.CYPE:
                por_fuente.setdefault(t.fuente, []).append(t)
        for nombre, lista in por_fuente.items():
            fuente = fuentes.get(nombre)
            if fuente is None:
                informe.diferencias.append(f"No se encontró la fuente '{nombre}' para verificar")
                continue
            originales = {e.id: e for e in fuente.entidades(ids=[t.id_origen for t in lista])}
            for t in lista:
                salida_e = entidades.get(t.id_salida)
                origen_e = originales.get(t.id_origen)
                if salida_e is None or origen_e is None:
                    informe.diferencias.append(f"Entidad faltante: {nombre}:{t.id_origen}")
                    continue
                problema = self._comparar(origen_e, salida_e, t)
                if problema:
                    informe.diferencias.append(f"{nombre}:{t.id_origen} ({origen_e.capa}): {problema}")
                informe.entidades_cype_verificadas += 1

        for t in trazas.values():
            if t.origen is not OrigenEntidad.AGENTE:
                continue
            e = entidades.get(t.id_salida)
            if e is None:
                continue
            capa = capas.get(e.capa)
            if capa is None:
                informe.diferencias.append(f"Agente '{t.autor}' escribió en la capa '{e.capa}', que no está en el estándar")
            elif not capa.permite(t.autor):
                informe.diferencias.append(f"Agente '{t.autor}' escribió en la capa '{e.capa}' sin permiso")
            informe.entidades_agentes_verificadas += 1
        return informe

    def _comparar(self, original: EntidadDibujo, salida: EntidadDibujo, traza: RegistroTraza) -> str:
        if not traza.transformacion.es_rigida:
            return "transformación no rígida (deformaría el diseño)"
        if original.tipo is not salida.tipo:
            return f"cambió el tipo {original.tipo.value} -> {salida.tipo.value}"
        if original.capa != salida.capa:
            return f"cambió la capa {original.capa} -> {salida.capa}"
        if (original.texto or "") != (salida.texto or ""):
            return f"cambió el texto '{original.texto}' -> '{salida.texto}'"
        if (original.radio is None) != (salida.radio is None) or (
            original.radio is not None and abs(original.radio - (salida.radio or 0)) > self._tol
        ):
            return "cambió el radio"
        if original.altura is not None and salida.altura is not None and abs(original.altura - salida.altura) > self._tol:
            return "cambió la altura del texto"
        esperado = [traza.transformacion.aplicar(p) for p in original.puntos]
        if traza.estirada:
            return self._comparar_estirada(original, salida, esperado)
        if len(esperado) != len(salida.puntos):
            return f"cambió el número de vértices {len(esperado)} -> {len(salida.puntos)}"
        if not self._mismos_puntos(esperado, list(salida.puntos), traza.transformacion.es_espejo):
            return "la geometría no coincide con la original transformada"
        return ""

    def _comparar_estirada(self, original: EntidadDibujo, salida: EntidadDibujo, esperado: list[Punto]) -> str:
        """STRETCH: solo líneas verticales de referencia; pueden cambiar de largo, pero deben
        seguir verticales y en la misma posición horizontal."""
        if original.capa not in self._elasticas:
            return f"se estiró una entidad de la capa {original.capa}, que no es de referencia"
        if original.tipo.value != "linea" or len(salida.puntos) != 2:
            return "solo se pueden estirar líneas"
        a, b = salida.puntos
        if abs(a.x - b.x) > self._tol or abs(esperado[0].x - esperado[1].x) > self._tol:
            return "la línea estirada no es vertical"
        if abs(a.x - esperado[0].x) > self._tol:
            return "la línea estirada cambió de posición horizontal"
        return ""

    def _mismos_puntos(self, a: list[Punto], b: list[Punto], espejo: bool) -> bool:
        if all(p.cerca(q, self._tol) for p, q in zip(a, b)):
            return True
        if not espejo:
            return False
        # Un espejo invierte el sentido de recorrido: se acepta el mismo conjunto de puntos.
        restantes = list(b)
        for p in a:
            par = next((q for q in restantes if p.cerca(q, self._tol)), None)
            if par is None:
                return False
            restantes.remove(par)
        return True
