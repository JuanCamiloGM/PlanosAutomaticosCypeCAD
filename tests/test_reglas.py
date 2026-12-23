"""Cada error que reportó el usuario es un caso que su regla debe detectar (y el caso bien hecho
debe pasar). Si alguien rompe una regla, estas pruebas lo dicen antes de llegar a un plano."""

import os

import pytest

from planos.composicion.contenedor import Contenedor
from planos.core.modelos.bloque import Bloque
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.datos_proyecto import DatosProyecto
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.hoja import Hoja
from planos.core.modelos.parametros_placa import ParametrosPlaca
from planos.core.modelos.proyecto_localizado import ProyectoLocalizado
from planos.core.modelos.punto import Punto
from planos.core.servicios.reglas.regla_achurados_por_capa import ReglaAchuradosPorCapa
from planos.core.servicios.reglas.regla_filas_alineadas import ReglaFilasAlineadas
from planos.core.servicios.reglas.regla_panos_vacios import ReglaPanosVacios
from planos.core.servicios.reglas.regla_riostras import ReglaRiostras
from planos.core.servicios.reglas.regla_separacion_viguetas import ReglaSeparacionViguetas
from planos.core.servicios.reglas.regla_textos_sin_montar import ReglaTextosSinMontar
from planos.core.servicios.reglas.regla_viguetas_fuera_de_vigas import ReglaViguetasFueraDeVigas
from planos.core.tipos.alineacion_texto import AlineacionTexto
from planos.core.tipos.estado_regla import EstadoRegla
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.tipo_bloque import TipoBloque
from planos.infraestructura.dibujo.fabrica_documentos_ezdxf import FabricaDocumentosEzdxf
from planos.infraestructura.geometria.geometria_paneles_shapely import GeometriaPanelesShapely

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENEDOR = Contenedor(RAIZ)
GEO = GeometriaPanelesShapely()
CAPAS = ("VIG_CARAS", "VIGUETAS", "VIGUETAS-TEXTO", "ACHURADO FUERTE", "ALZ_CONT_VIG_HORMIGON")


def _ctx(placa: ParametrosPlaca | None = None) -> ContextoEjecucion:
    doc = FabricaDocumentosEzdxf().nuevo("salida")
    for c in CAPAS:
        doc.asegurar_capa(DefCapa(c, 7, agentes=("todos",)))
    ctx = ContextoEjecucion(
        ProyectoLocalizado(r"C:\x\EST-0999", "EST-0999", "x", None), DatosProyecto("EST-0999", ("X",), "2026"),
        CONTENEDOR.configuracion, "", "", doc, placas={"N+3.00": placa} if placa else {},
    )
    ctx.hojas = [Hoja(1, Caja(-10, -10, 33, 20.5), Caja(-9, -9, 32, 19))]
    return ctx


def _planta(ctx: ContextoEjecucion) -> Bloque:
    """Un paño de 4 x 3 rodeado de vigas de 0.30 (caras en VIG_CARAS)."""
    ids = []
    for x0, y0, x1, y1 in ((0, 0, 4, 3), (-0.3, -0.3, 4.3, 3.3)):
        esquinas = [Punto(x0, y0), Punto(x1, y0), Punto(x1, y1), Punto(x0, y1)]
        for a, b in zip(esquinas, esquinas[1:] + esquinas[:1]):
            ids.append(ctx.salida.agregar_linea(a, b, "VIG_CARAS", "cype"))
    b = Bloque("planta", TipoBloque.PLANTA_PISO, ids, Caja(-0.3, -0.3, 4.3, 3.3), "N+3.00", hoja=0)
    ctx.bloques.append(b)
    return b


def _vigueta(ctx, b, x, y0=0.0, y1=3.0, ancho=0.10):
    for xx in (x, x + ancho):
        b.ids.append(ctx.salida.agregar_linea(Punto(xx, y0), Punto(xx, y1), "VIGUETAS", "placa_aligerada"))


PLACA = ParametrosPlaca("N+3.00", 0.10, 0.45, 0.70, Orientacion.VERTICAL)
CENTRADAS = [0.55 + k * 0.70 for k in range(5)]  # 4 m de paño: 5 viguetas, 0.55 libres a cada lado


def _estado(regla, ctx):
    return regla.verificar(ctx).estado


def test_vgt01_vigueta_que_cruza_la_viga_se_detecta():
    ctx = _ctx(PLACA)
    b = _planta(ctx)
    _vigueta(ctx, b, 1.0, y0=-0.5, y1=3.5)  # error reportado: viguetas dentro de la viga principal
    assert _estado(ReglaViguetasFueraDeVigas(GEO), ctx) is EstadoRegla.FALLA


def test_vgt01_vigueta_de_cara_a_cara_pasa():
    ctx = _ctx(PLACA)
    b = _planta(ctx)
    _vigueta(ctx, b, 1.0)
    assert _estado(ReglaViguetasFueraDeVigas(GEO), ctx) is EstadoRegla.CUMPLE


def test_vgt02_vigueta_en_pano_vacio_se_detecta():
    ctx = _ctx(ParametrosPlaca("N+3.00", 0.10, 0.45, 0.70, Orientacion.VERTICAL, (1,)))
    b = _planta(ctx)
    _vigueta(ctx, b, 1.0)  # error reportado: se tapó el vacío de la escalera
    assert _estado(ReglaPanosVacios(GEO), ctx) is EstadoRegla.FALLA


def test_vgt03_viguetas_no_centradas_se_detectan_y_centradas_pasan():
    mal = _ctx(PLACA)
    b = _planta(mal)
    for x in [0.30 + k * 0.70 for k in range(5)]:
        _vigueta(mal, b, x)  # error reportado: no se centraron en el paño
    assert _estado(ReglaSeparacionViguetas(GEO), mal) is EstadoRegla.FALLA
    bien = _ctx(PLACA)
    b = _planta(bien)
    for x in CENTRADAS:
        _vigueta(bien, b, x)
    assert _estado(ReglaSeparacionViguetas(GEO), bien) is EstadoRegla.CUMPLE


def test_vgt03_separacion_distinta_a_la_solicitud_se_detecta():
    ctx = _ctx(PLACA)
    b = _planta(ctx)
    for x in (0.95, 1.85, 2.75):  # ejes cada 0.90 en vez de 0.70
        _vigueta(ctx, b, x)
    assert _estado(ReglaSeparacionViguetas(GEO), ctx) is EstadoRegla.FALLA


def test_vgt04_luz_mayor_que_el_maximo_sin_riostra_se_detecta():
    ctx = _ctx(ParametrosPlaca("N+3.00", 0.10, 0.25, 0.70, Orientacion.VERTICAL))  # máx. 10 x 0.25 = 2.5 m < 3 m
    b = _planta(ctx)
    for x in CENTRADAS:
        _vigueta(ctx, b, x)
    assert _estado(ReglaRiostras(GEO), ctx) is EstadoRegla.FALLA
    for y in (1.45, 1.55):  # una riostra a media luz: tramos de 1.45 m
        b.ids.append(ctx.salida.agregar_linea(Punto(0, y), Punto(4, y), "VIGUETAS", "placa_aligerada"))
    assert _estado(ReglaRiostras(GEO), ctx) is EstadoRegla.CUMPLE


def test_cap02_achurado_con_color_fijo_se_detecta():
    ctx = _ctx()
    contorno = [Punto(0, 0), Punto(1, 0), Punto(1, 1), Punto(0, 1)]
    i = ctx.salida.agregar_achurado(contorno, "SOLID", 1.0, "ACHURADO FUERTE", "achurado_columnas")
    assert _estado(ReglaAchuradosPorCapa(), ctx) is EstadoRegla.CUMPLE
    otro = _ctx()
    j = otro.salida.agregar_achurado(contorno, "SOLID", 1.0, "ACHURADO FUERTE", "achurado_columnas")
    otro.salida.drawing.entitydb[j].dxf.color = 7  # error reportado: columnas blancas
    assert i and _estado(ReglaAchuradosPorCapa(), otro) is EstadoRegla.FALLA


def test_txt01_texto_montado_sobre_otro_se_detecta():
    ctx = _ctx(PLACA)
    b = _planta(ctx)
    for autor in ("cype", "placa_aligerada"):
        b.ids.append(ctx.salida.agregar_texto("VT (0.10X0.45)", Punto(2, 1.5), 0.06, "Standard", "VIGUETAS-TEXTO",
                                              autor, AlineacionTexto.CENTRO_MEDIO))
    assert _estado(ReglaTextosSinMontar(), ctx) is EstadoRegla.FALLA


def _despiece(ctx, nombre, x, alto_arriba, alto_abajo):
    ids = [
        ctx.salida.agregar_linea(Punto(x, 0), Punto(x + 3, 0), "ALZ_CONT_VIG_HORMIGON", "cype"),
        ctx.salida.agregar_linea(Punto(x, alto_arriba), Punto(x, -alto_abajo), "VIGUETAS", "cype"),
    ]
    b = Bloque(nombre, TipoBloque.DESPIECE_VIGA, ids, Caja(x, -alto_abajo, x + 3, alto_arriba), nombre,
               orden=(1, int(nombre[-1])), piso=1, hoja=0, ancla=alto_arriba)
    ctx.bloques.append(b)


def test_vig03_fila_desigual_en_altura_se_detecta():
    ctx = _ctx()
    _despiece(ctx, "Pórtico 1", 0, 1.0, 0.8)
    _despiece(ctx, "Pórtico 2", 4, 0.7, 0.8)  # error reportado: vigas no alineadas (burbujas más abajo)
    assert _estado(ReglaFilasAlineadas(), ctx) is EstadoRegla.FALLA
    bien = _ctx()
    _despiece(bien, "Pórtico 1", 0, 1.0, 0.8)
    _despiece(bien, "Pórtico 2", 4, 1.0, 0.8)
    assert _estado(ReglaFilasAlineadas(), bien) is EstadoRegla.CUMPLE


def test_toda_regla_automatica_tiene_su_verificacion():
    assert CONTENEDOR.inspector().faltantes() == []


@pytest.mark.parametrize("regla", ["VGT-01", "VGT-02", "VGT-03", "VGT-04", "CAP-02", "TXT-01", "VIG-03"])
def test_los_errores_reportados_estan_en_el_catalogo(regla):
    assert regla in CONTENEDOR.configuracion.reglas


def test_hoj04_fila_de_zapatas_y_vcim_alineados_por_eje_no_es_desorden():
    """Falso positivo encontrado en 0334: los VCIM de una fila sobresalen por arriba de las zapatas."""
    from planos.core.servicios.reglas.regla_orden_hojas import ReglaOrdenHojas

    ctx = _ctx()
    filas = (("C1", TipoBloque.DESPIECE_ZAPATA, 0, -3.0, 2), ("C2", TipoBloque.DESPIECE_ZAPATA, 3, 0, 2),  # C1 alta
             ("Pórtico 1", TipoBloque.DESPIECE_VCIM, 6, 0.5, 2.8), ("Pórtico 2", TipoBloque.DESPIECE_VCIM, 0, -6, -4))
    for nombre, tipo, x, y0, y1 in filas:
        i = ctx.salida.agregar_linea(Punto(x, y0), Punto(x + 2, y1), "VIGUETAS", "x")
        ctx.bloques.append(Bloque(nombre, tipo, [i], Caja(x, y0, x + 2, y1), nombre, hoja=0))
    assert _estado(ReglaOrdenHojas(), ctx) is EstadoRegla.CUMPLE


def test_int04_el_stretch_mueve_la_seccion_entera():
    """Error de EST-0398: las barras de la sección están en capas ARM_* y se movían con el alzado."""
    from planos.agentes.agente_alineador_vigas import AgenteAlineadorVigas
    from planos.core.modelos.resultado_agente import ResultadoAgente
    from planos.core.modelos.transformacion import Transformacion
    from planos.core.servicios.reglas.regla_secciones_enteras import ReglaSeccionesEnteras
    from planos.core.tipos.estado_agente import EstadoAgente

    ctx = _ctx()
    cype = FabricaDocumentosEzdxf().nuevo("EST")
    capas = ("ALZ_CONT_VIG_HORMIGON", "ALZ_REF_COT_LIN_AUX_COTA", "ARM_LONGITUDINAL_#5", "SEC_CONT_VIG_HORMIGON_SECCION", "ALZ_REF_REF_REFERENCIA")
    for c in capas:
        cype.asegurar_capa(DefCapa(c, 7, agentes=("todos",)))
    for n, (x, alto) in enumerate(((0.0, 3.0), (10.0, 1.5)), start=1):
        ids = [
            cype.agregar_linea(Punto(x, 0), Punto(x + 5, 0), capas[0], "cype"),
            cype.agregar_linea(Punto(x, -1), Punto(x, alto - 0.2), capas[1], "cype"),
            cype.agregar_circulo(Punto(x, alto - 0.1), 0.1, capas[4], "cype"),
            cype.agregar_polilinea([Punto(x + 6, -0.3), Punto(x + 6.5, -0.3), Punto(x + 6.5, 0.9), Punto(x + 6, 0.9)], capas[3], "cype", cerrada=True),
            cype.agregar_circulo(Punto(x + 6.1, 0.8), 0.01, capas[2], "cype"),
            cype.agregar_circulo(Punto(x + 6.1, -0.2), 0.01, capas[2], "cype"),
        ]
        nuevos = ctx.salida.importar(cype, ids, Transformacion.identidad())
        ctx.bloques.append(Bloque(f"Pórtico {n}", TipoBloque.DESPIECE_VIGA, nuevos, ctx.salida.caja_de(nuevos), f"Pórtico {n}",
                                  orden=(1, n), piso=1, hoja=0, ancla=ctx.salida.caja_de(nuevos).ymax))
    AgenteAlineadorVigas()._trabajar(ctx, ResultadoAgente("a", "a", EstadoAgente.OK))
    assert _estado(ReglaFilasAlineadas(), ctx) is EstadoRegla.CUMPLE
    assert _estado(ReglaSeccionesEnteras(), ctx) is EstadoRegla.CUMPLE
    barra = next(i for i in ctx.bloques[1].ids if ctx.salida.entidades(ids=[i])[0].capa == capas[2])
    ctx.salida.transformar([barra], Transformacion.traslacion(0, 0.3))
    assert _estado(ReglaSeccionesEnteras(), ctx) is EstadoRegla.FALLA


def test_vcim_manda_el_dwg_con_nombres_v0():
    from planos.core.modelos.fuente_cype import FuenteCype
    from planos.core.modelos.marco import Marco
    from planos.core.servicios.selector_fuentes import SelectorFuentes
    from planos.core.tipos.tipo_marco import TipoMarco

    def fuente(nombre, fecha, viga):
        marco = Marco(nombre, 0, Caja(0, 0, 1, 1), TipoMarco.PLANTA_VCIM, "", (), (viga,))
        return FuenteCype(nombre, "", "", fecha, (marco,))

    marcos, _ = SelectorFuentes().elegir([fuente("EST", 1.0, "V-001"), fuente("VCIM", 2.0, "V-101")], TipoMarco.PLANTA_VCIM)
    assert marcos[0].fuente == "EST"
