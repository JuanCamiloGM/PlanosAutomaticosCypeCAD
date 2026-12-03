from planos.core.contratos.i_analista_proyecto import IAnalistaProyecto
from planos.core.modelos.dictamen_analista import DictamenAnalista
from planos.core.modelos.expediente_proyecto import ExpedienteProyecto


class AnalistaReglas(IAnalistaProyecto):
    """Analista sin IA: deja las recomendaciones conservadoras de las reglas y lo dice."""

    necesita_imagenes = False

    def __init__(self, nota: str) -> None:
        self._nota = nota

    def analizar(self, expediente: ExpedienteProyecto) -> DictamenAnalista:
        pendientes = len(expediente.decisiones)
        return DictamenAnalista(
            resumen=f"Análisis por reglas: {pendientes} decisiones de criterio para confirmar.",
            decisiones=list(expediente.decisiones),
            con_ia=False,
            nota=self._nota,
        )
