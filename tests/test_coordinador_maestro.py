import os

import ezdxf

from planos.agentes.agente_base import AgenteBase
from planos.casos_uso.coordinador_maestro import CoordinadorMaestro
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.proyecto_localizado import ProyectoLocalizado
from planos.core.modelos.punto import Punto
from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.estado_agente import EstadoAgente
from planos.infraestructura.configuracion.repositorio_configuracion_yaml import RepositorioConfiguracionYaml
from planos.infraestructura.dibujo.documento_ezdxf import DocumentoEzdxf
from planos.infraestructura.progreso.notificador_memoria import NotificadorMemoria

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Importa(AgenteBase):
    nombre, descripcion = "importa", "importa de CYPE"

    def _trabajar(self, ctx, res):
        f = ctx.documentos_fuente["F"]
        ctx.salida.importar(f, [e.id for e in f.entidades()], Transformacion.traslacion(5, 0))
        return True


class Altera(AgenteBase):
    """Agente defectuoso: cambia un texto de CYPE por fuera del contrato."""

    nombre, descripcion = "altera", "rompe la integridad"

    def _trabajar(self, ctx, res):
        ctx.salida.asegurar_capa(ctx.configuracion.capa("TITULO"))
        ctx.salida.agregar_linea(Punto(0, 0), Punto(1, 0), "TITULO", self.nombre)
        texto = next(e for e in ctx.salida.drawing.modelspace() if e.dxftype() == "TEXT")
        texto.dxf.text = "V-999"
        ctx.salida._actualizar([texto.dxf.handle])
        return True


class Depende(AgenteBase):
    nombre, descripcion, requiere = "depende", "usa lo de 'altera'", ("altera",)

    def _trabajar(self, ctx, res):
        raise AssertionError("no debía ejecutarse")


class Independiente(AgenteBase):
    nombre, descripcion = "titulos", "no depende de nadie"

    def _trabajar(self, ctx, res):
        ctx.salida.asegurar_capa(ctx.configuracion.capa("TITULO"))
        ctx.salida.agregar_linea(Punto(0, 5), Punto(1, 5), "TITULO", self.nombre)
        return True


def test_el_maestro_revierte_al_que_rompe_la_integridad_y_sigue():
    doc = ezdxf.new()
    doc.modelspace().add_text("V-001", height=0.1, dxfattribs={"layer": "VIG_DIM_VIGAS"}).set_placement((0, 0))
    fuente = DocumentoEzdxf(doc, "F", solo_lectura=True)
    config = RepositorioConfiguracionYaml(os.path.join(RAIZ, "config", "catalogos")).cargar()
    salida = DocumentoEzdxf(DocumentoEzdxf.nuevo_drawing(), "salida", solo_lectura=False)
    ctx = ContextoEjecucion(ProyectoLocalizado("x", "EST-0001", "x", None), DatosProyecto("EST-0001", (), "2026"),
                            config, "", "", salida, documentos_fuente={"F": fuente})
    agentes = [Importa(), Altera(), Depende(), Independiente()]
    registro = CoordinadorMaestro(NotificadorMemoria()).ejecutar(agentes, ctx, 4)
    estados = {r.agente: r.estado for r in ctx.resultados}
    assert estados == {"importa": EstadoAgente.OK, "altera": EstadoAgente.ERROR,
                       "depende": EstadoAgente.OMITIDO, "titulos": EstadoAgente.OK}
    assert registro.metricas["revertidos"] == 2
    textos = [e.texto for e in salida.entidades() if e.tipo.es_texto]
    lineas = [e for e in salida.entidades(capas=["TITULO"])]
    assert textos == ["V-999"]  # cambio por fuera del contrato: no se puede deshacer
    assert any(h.severidad.value == "critico" for h in registro.hallazgos)  # y queda reportado como crítico
    assert len(lineas) == 1  # la línea de 'altera' se deshizo; la de 'titulos' quedó
