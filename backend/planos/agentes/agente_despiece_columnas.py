from __future__ import annotations

from planos.agentes.agente_base import AgenteBase
from planos.agentes.armador_columnas import ArmadorColumnas
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_agente import ResultadoAgente
from planos.core.servicios.selector_despieces_columna import SelectorDespiecesColumna
from planos.core.servicios.selector_secciones_columna import SelectorSeccionesColumna
from planos.core.tipos.severidad import Severidad
from planos.core.tipos.tipo_bloque import TipoBloque


class AgenteDespieceColumnas(AgenteBase):
    """Despiece de columnas como en las entregas: solo la vista YY, la sección arriba y el título
    abajo, una columna al lado de la otra."""

    nombre = "despiece_columnas"
    descripcion = "Arma el despiece de columnas (vista YY, sección y título)"
    requiere = ("inventario",)

    def _trabajar(self, ctx: ContextoEjecucion, res: ResultadoAgente) -> bool:
        elegidos, avisos, problemas = SelectorDespiecesColumna(ctx.configuracion.cype).elegir(ctx.fuentes, ctx.documentos_fuente)
        for a in avisos:
            res.agregar(Severidad.AVISO, a)
        for p in problemas:
            res.agregar(Severidad.ERROR, p)
        if not elegidos:
            res.agregar(Severidad.AVISO, "FALTA el despiece de columnas: CYPE no lo exportó, o los marcos quedaron por fuera por estar a otra escala")
            return False
        self._preparar_capas(ctx, ArmadorColumnas.CAPA_TITULO)
        ctx.salida.asegurar_estilo_texto(ctx.configuracion.estilos_texto[ctx.configuracion.columnas.estilo])
        armador = ArmadorColumnas(ctx, self.nombre)
        niveles: list[str] = []
        for x in elegidos:
            ctx.bloques.append(armador.armar(ctx.documentos_fuente[x.fuente], x))
            niveles += [n for n in x.despiece.niveles_distintos if n not in niveles]
            distintas = SelectorSeccionesColumna().distintas(x.despiece)
            if len(distintas) > 1:
                res.agregar(Severidad.INFO, f"{'='.join(x.nombres)}: la sección no es igual en toda la altura (cambia el armado o la medida); van {len(distintas)}",
                            "; ".join(f"Sección {s.letra}: {', '.join(s.firma)}" for s in distintas))
            if solapadas := [s.letra for s in distintas if s.en_traslapo]:
                res.agregar(Severidad.AVISO, f"{'='.join(x.nombres)}: CYPE solo cortó en zona de traslapo; "
                            f"la sección {', '.join(solapadas)} muestra barras repetidas")
        if niveles:
            res.agregar(Severidad.AVISO, "En el despiece de columnas el nombre del nivel y su cota no coinciden; van los dos. "
                        "Corrija las cotas en CYPE y reexporte", "; ".join(niveles))
        bloques = ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA)
        res.metricas["despieces"] = len(bloques)
        res.metricas["columnas"] = sum(len(x.nombres) for x in elegidos)
        res.agregar(Severidad.INFO, f"{len(bloques)} despieces de columna", ", ".join(b.etiqueta for b in bloques))
        return True
