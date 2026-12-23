"""Los agentes de columnas y escaleras con un DWG de CYPE simulado: se arma el despiece, se daña a
propósito y la regla lo tiene que detectar."""

from planos.agentes.agente_despiece_columnas import AgenteDespieceColumnas
from planos.agentes.agente_despiece_escaleras import AgenteDespieceEscaleras
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.modelos.punto import Punto
from planos.core.modelos.transformacion import Transformacion
from planos.core.servicios.reglas.regla_columnas_alineadas import ReglaColumnasAlineadas
from planos.core.servicios.reglas.regla_columnas_completas import ReglaColumnasCompletas
from planos.core.servicios.reglas.regla_columnas_con_despiece import ReglaColumnasConDespiece
from planos.core.servicios.reglas.regla_escaleras_completas import ReglaEscalerasCompletas
from planos.core.tipos.estado_agente import EstadoAgente
from planos.core.tipos.estado_regla import EstadoRegla
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.core.tipos.tipo_entidad import TipoEntidad
from planos.core.tipos.tipo_marco import TipoMarco
from planos.infraestructura.dibujo.fabrica_documentos_ezdxf import FabricaDocumentosEzdxf
from tests.test_despiece_columnas import _columna, _escalera, _Hoja
from tests.test_reglas import _ctx, _estado


def _fuente(ctx, nombre, hoja, tipo):
    """Pasa la hoja simulada a un documento de dibujo y la agrega al contexto como un DWG de CYPE."""
    doc = FabricaDocumentosEzdxf().nuevo(nombre)
    ids = []
    for e in hoja.ents:
        doc.asegurar_capa(DefCapa(e.capa, 7, agentes=("todos",)))
        if e.tipo.es_texto:
            ids.append(doc.agregar_texto(e.texto, e.puntos[0], 0.1, "Standard", e.capa, "cype"))
        elif e.tipo is TipoEntidad.POLILINEA:
            c = e.caja
            ids.append(doc.agregar_polilinea([Punto(c.xmin, c.ymin), Punto(c.xmax, c.ymin), Punto(c.xmax, c.ymax),
                                              Punto(c.xmin, c.ymax)], e.capa, "cype", cerrada=True))
        else:
            ids.append(doc.agregar_linea(*e.puntos, e.capa, "cype"))
    ctx.documentos_fuente[nombre] = doc
    ctx.fuentes.append(FuenteCype(nombre, "", "", 1.0, (Marco(nombre, 0, Caja(-1, -1, 60, 12), tipo, "", tuple(ids)),)))


def _con_columnas(*hojas):
    ctx = _ctx()
    for i, h in enumerate(hojas):
        _fuente(ctx, f"COL{i}", h, TipoMarco.COLUMNAS)
    assert AgenteDespieceColumnas().ejecutar(ctx).estado is not EstadoAgente.ERROR
    return ctx


def _borrar(ctx, id_):
    ctx.salida.drawing.modelspace().delete_entity(ctx.salida.drawing.entitydb[id_])
    ctx.salida._cache = None  # se borró por fuera del contrato, a propósito


def _textos(ctx, bloque):
    return [e.texto_plano for e in ctx.salida.entidades(ids=bloque.ids) if e.tipo.es_texto]


def test_despiece_con_una_seccion_sin_marcas_ni_titulo_de_seccion():
    ctx = _con_columnas(_columna())
    b, = ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA)
    textos = _textos(ctx, b)
    assert b.etiqueta == "C1=C2" and textos.count("8#5 L=600") == 1  # solo la vista YY
    assert not any(t.startswith("Sección") or t in "ABC" for t in textos)
    assert _estado(ReglaColumnasCompletas(), ctx) is EstadoRegla.CUMPLE


def test_despiece_con_refuerzo_que_cambia_lleva_titulos_y_marcas_a_los_lados():
    ctx = _con_columnas(_columna(barras=("8#5", "12#5", "8#5")))
    b, = ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA)
    textos = _textos(ctx, b)
    assert "Sección B-B" in textos and "Sección C-C" in textos and textos.count("B") == textos.count("C") == 2
    cuerpo = next(e.caja for e in ctx.salida.entidades(ids=b.ids, capas=["ALZADO_COLUMNA_DE_HORMIGON"]))
    marcas = [e.caja.centro.x for e in ctx.salida.entidades(ids=b.ids) if e.tipo.es_texto and e.texto_plano == "B"]
    assert min(marcas) < cuerpo.xmin and max(marcas) > cuerpo.xmax
    assert _estado(ReglaColumnasCompletas(), ctx) is EstadoRegla.CUMPLE


def test_col02_detecta_una_barra_o_una_seccion_perdida():
    for buscado in ("8#5 L=600", "8#5"):
        ctx = _con_columnas(_columna())
        b, = ctx.bloques_de(TipoBloque.DESPIECE_COLUMNA)
        _borrar(ctx, next(e.id for e in ctx.salida.entidades(ids=b.ids) if e.tipo.es_texto and e.texto_plano == buscado))
        assert _estado(ReglaColumnasCompletas(), ctx) is EstadoRegla.FALLA


def test_col01_columna_de_la_planta_sin_despiece_se_detecta():
    ctx = _con_columnas(_columna("C1=C2"))
    capa = ctx.configuracion.cype.capa_nombre_columna
    ctx.salida.asegurar_capa(DefCapa(capa, 7, agentes=("todos",)))
    ids = [ctx.salida.agregar_texto(n, Punto(i, 0), 0.1, "Standard", capa, "cype") for i, n in enumerate(("C1", "C2"))]
    planta = Bloque("p", TipoBloque.PLANTA_CIMENTACION, ids, Caja(0, 0, 5, 5), "planta")
    ctx.bloques.append(planta)
    assert _estado(ReglaColumnasConDespiece(), ctx) is EstadoRegla.CUMPLE
    planta.ids.append(ctx.salida.agregar_texto("C3", Punto(3, 0), 0.1, "Standard", capa, "cype"))
    assert _estado(ReglaColumnasConDespiece(), ctx) is EstadoRegla.FALLA


def test_col03_columnas_a_distinta_altura_se_detecta():
    ctx = _con_columnas(_columna("C1"), _columna("C2", barras=("8#5", "12#5", "8#5")))
    for b in ctx.bloques:
        b.hoja = 0
    assert _estado(ReglaColumnasAlineadas(), ctx) is EstadoRegla.CUMPLE
    b = ctx.bloques[0]
    ctx.salida.transformar(b.ids, Transformacion.traslacion(0, 0.5))
    b.caja = b.caja.desplazada(0, 0.5)
    assert _estado(ReglaColumnasAlineadas(), ctx) is EstadoRegla.FALLA


def test_esc01_escalera_incompleta_se_detecta():
    ctx = _ctx()
    h = _Hoja()
    _escalera(h, 0, "Escalera 1")
    _escalera(h, 10, "Escalera 2")
    _fuente(ctx, "ESC", h, TipoMarco.ESCALERA)
    AgenteDespieceEscaleras().ejecutar(ctx)
    assert [b.etiqueta for b in ctx.bloques_de(TipoBloque.DESPIECE_ESCALERA)] == ["Escalera 1", "Escalera 2"]
    assert _estado(ReglaEscalerasCompletas(), ctx) is EstadoRegla.CUMPLE
    _borrar(ctx, next(e.id for e in ctx.salida.entidades(capas=["ESC_BARRAS_ARMADURA_LONGITUDINAL"])))
    assert _estado(ReglaEscalerasCompletas(), ctx) is EstadoRegla.FALLA
