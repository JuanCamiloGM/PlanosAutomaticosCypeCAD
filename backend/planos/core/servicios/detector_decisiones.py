from __future__ import annotations

from planos.core.contratos.i_documento_dibujo import IDocumentoDibujo
from planos.core.modelos.decision import Decision
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.modelos.opcion_decision import OpcionDecision
from planos.core.servicios.medidor_escala import MedidorEscala
from planos.core.servicios.selector_fuentes import SelectorFuentes
from planos.core.tipos.tipo_decision import TipoDecision
from planos.core.tipos.tipo_marco import TipoMarco


class DetectorDecisiones:
    """Encuentra las situaciones que piden criterio y las convierte en preguntas con opciones.

    La recomendación por regla es siempre la conservadora: no descartar nada que el usuario no
    haya confirmado, salvo lo que rompería la escala del plano.
    """

    TIPOS_ESCALA = (
        TipoMarco.PLANTA_CIMENTACION, TipoMarco.PLANTA_VCIM, TipoMarco.DESPIECE_VCIM,
        TipoMarco.PLANTA_PISO, TipoMarco.DESPIECE_VIGAS, TipoMarco.COLUMNAS,
    )

    CAPA_TABLA_LOSA = "TAB_CAR_LOSA"

    def detectar(self, fuentes: list[FuenteCype], documentos: dict[str, IDocumentoDibujo]) -> list[Decision]:
        return self._niveles_duplicados(fuentes, documentos) + self._escalas(fuentes, documentos)

    def _con_losa(self, m: Marco, documentos: dict[str, IDocumentoDibujo]) -> bool:
        doc = documentos.get(m.fuente)
        return doc is not None and any(e.capa == self.CAPA_TABLA_LOSA for e in doc.entidades(ids=m.ids))

    def _niveles_duplicados(self, fuentes: list[FuenteCype], documentos: dict[str, IDocumentoDibujo]) -> list[Decision]:
        marcos, _ = SelectorFuentes().elegir_por_nombre(fuentes, TipoMarco.PLANTA_PISO)
        por_nivel: dict[str, list[Marco]] = {}
        for m in marcos:
            por_nivel.setdefault(m.titulo or m.clave, []).append(m)
        decisiones = []
        for nivel, lista in por_nivel.items():
            if len(lista) < 2:
                continue
            claves = [m.clave for m in lista]
            opciones = [OpcionDecision("todas", "Incluir todas las plantas de este nivel")]
            for m in lista:
                otras = tuple(c for c in claves if c != m.clave)
                opciones.append(OpcionDecision(f"solo:{m.clave}", f"Solo {m.clave} ({self._rango(m)})", otras))
            con_losa = [m for m in lista if self._con_losa(m, documentos)]
            contexto = "; ".join(
                f"{m.clave}: {len(m.nombres_vigas)} vigas ({self._rango(m)}), "
                f"{'con' if m in con_losa else 'sin'} tabla de losa" for m in lista
            )
            if len(con_losa) == 1:
                recomendada = f"solo:{con_losa[0].clave}"
                justificacion = (
                    f"Solo {con_losa[0].clave} trae la tabla de losa de CYPE: es la planta de entrepiso. Las demás "
                    "son otros planos con el mismo título (p. ej. vigas de fundación)."
                )
            else:
                recomendada = "todas"
                justificacion = "Por regla no se descarta ninguna planta sin su confirmación."
            decisiones.append(Decision(
                clave=f"nivel:{nivel}",
                tipo=TipoDecision.NIVEL_DUPLICADO,
                pregunta=f"El nivel {nivel} aparece en {len(lista)} plantas distintas. ¿Cuáles van al plano?",
                contexto=contexto,
                opciones=tuple(opciones),
                recomendada=recomendada,
                justificacion=justificacion,
                evidencia=tuple(claves),
            ))
        return decisiones

    def _escalas(self, fuentes: list[FuenteCype], documentos: dict[str, IDocumentoDibujo]) -> list[Decision]:
        medidor = MedidorEscala()
        decisiones = []
        for f in fuentes:
            doc = documentos.get(f.nombre)
            if doc is None:
                continue
            for m in f.marcos:
                if m.tipo not in self.TIPOS_ESCALA:
                    continue
                factor = medidor.factor(doc.entidades(ids=m.ids))
                if factor is None or abs(factor - 1.0) <= 0.03:
                    continue
                decisiones.append(Decision(
                    clave=f"escala:{m.clave}",
                    tipo=TipoDecision.ESCALA_DISTINTA,
                    pregunta=f"El marco {m.clave} ({m.tipo.value}) está dibujado a otra escala (las cotas valen {factor:.2f} veces lo que miden). ¿Qué hago?",
                    contexto=f"Título: {m.titulo or 'sin título'}; vigas: {self._rango(m)}",
                    opciones=(
                        OpcionDecision("excluir", "Dejarlo fuera y reexportarlo desde CYPE a 1:50", (m.clave,)),
                        OpcionDecision("incluir", "Incluirlo igual (quedará a otra escala que el resto de la hoja)"),
                    ),
                    recomendada="excluir",
                    justificacion="Un dibujo a otra escala no puede escalarse sin alterar los datos de CYPE.",
                    evidencia=(m.clave,),
                ))
        return decisiones

    @staticmethod
    def _rango(m: Marco) -> str:
        if not m.nombres_vigas:
            return "sin vigas"
        return f"{m.nombres_vigas[0]}…{m.nombres_vigas[-1]}"
