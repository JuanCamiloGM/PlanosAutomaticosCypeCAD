"""Despiece de columnas y escaleras: que se separe bien y que no se pierda nada en silencio."""

from planos.core.modelos.caja import Caja
from planos.core.modelos.config_cype import ConfigCype
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.fuente_cype import FuenteCype
from planos.core.modelos.marco import Marco
from planos.core.modelos.punto import Punto
from planos.core.servicios.medidor_escala import MedidorEscala
from planos.core.servicios.selector_despieces_columna import SelectorDespiecesColumna
from planos.core.servicios.selector_secciones_columna import SelectorSeccionesColumna
from planos.core.servicios.separador_columnas import SeparadorColumnas
from planos.core.servicios.separador_escaleras import SeparadorEscaleras
from planos.core.tipos.tipo_entidad import TipoEntidad
from planos.core.tipos.tipo_marco import TipoMarco

CYPE = ConfigCype()


class _Hoja:
    """Lista de entidades con identificador automático."""

    def __init__(self, prefijo=""):
        self.ents, self._p = [], prefijo

    def linea(self, capa, x0, y0, x1, y1, tipo=TipoEntidad.LINEA):
        self.ents.append(EntidadDibujo(f"{self._p}{len(self.ents)}", tipo, capa, (Punto(x0, y0), Punto(x1, y1)), Caja(x0, y0, x1, y1)))
        return self.ents[-1].id

    def texto(self, capa, x, y, t):
        self.ents.append(EntidadDibujo(f"{self._p}{len(self.ents)}", TipoEntidad.TEXTO, capa, (Punto(x, y),), Caja(x, y, x + 0.4, y + 0.1), t))
        return self.ents[-1].id

    def entidades(self, ids=None, **_):
        return [e for e in self.ents if ids is None or e.id in set(ids)]


def _columna(nombre="C1=C2", barras=("8#5", "8#5", "8#5"), nivel="+3.000", prefijo="", dx=0.0):
    """Recuadro 0..20 x 0..10: vista XX en x=3, niveles en x=5, vista YY en x=7, secciones desde x=12."""
    h = _Hoja(prefijo)
    r = CYPE.capa_recuadro_columna
    h.linea(r, dx, 0, dx, 10)
    h.linea(r, dx + 20, 0, dx + 20, 10)
    h.linea(r, dx, 0, dx + 20, 0)
    h.linea(r, dx, 10, dx + 20, 10)
    h.texto(CYPE.capa_titulo_columna, dx + 9, 9.8, nombre)
    for x in (3, 7):
        h.linea("ALZADO_COLUMNA_DE_HORMIGON", dx + x, 1, dx + x + 0.4, 7, TipoEntidad.POLILINEA)
        h.texto("PILCP_ARM_LONG_REFERENCIA", dx + x + 1, 4, "8#5 L=600")
    for y, cota, piso in ((1, "+0.000", "N+0.00"), (4, nivel, "N+3.00")):
        h.linea("ALZADO_COTAS_DE_LAS_PLANTAS", dx + 5, y, dx + 5.5, y)
        h.texto("ALZADO_COTAS_DE_LAS_PLANTAS", dx + 5, y + 0.1, cota)
        h.texto(CYPE.capa_nombres_nivel_columna, dx + 1, y, piso)
    for i, (letra, b) in enumerate(zip("ABC", barras)):
        y = 0.5 + 3 * i
        h.texto(CYPE.capa_titulos_alzado_columna, dx + 13, y, f"Sección {letra}-{letra}")
        h.linea("SECC_HORMIGON", dx + 13, y + 0.8, dx + 13.4, y + 1.2, TipoEntidad.POLILINEA)
        h.texto(CYPE.capa_barras_seccion_columna, dx + 14, y + 1, b)
        h.texto(CYPE.capa_estribos_seccion_columna, dx + 15, y + 0.8, f"#3c/{12 if i == 0 else 8} L=141")
        for x in (2.4, 3.8):
            h.texto(CYPE.capa_marcas_corte_columna, dx + x, 0.7 + 2 * i, letra)
    return h


def _separar(h):
    return SeparadorColumnas(CYPE).separar(h.entidades())


def test_separa_vista_niveles_y_secciones_sin_perder_entidades():
    h = _columna()
    (d,), problemas = _separar(h)
    assert not problemas and d.nombres == ("C1", "C2")
    assert [s.letra for s in d.secciones] == ["A", "B", "C"]
    por = {e.id: e for e in h.ents}
    assert {por[i].caja.xmin for i in d.ids_vista} == {7, 8}  # nada de la vista XX
    llevadas = set(d.ids_vista + d.ids_cotas_nivel + d.ids_nombres_nivel) | {
        i for s in d.secciones for i in s.ids + s.ids_titulo + s.ids_marca}
    fuera = [e for e in h.ents if e.id not in llevadas]
    assert {e.capa for e in fuera if e.caja.xmin < 3 or e.caja.xmin > 4.5} <= {CYPE.capa_recuadro_columna, CYPE.capa_titulo_columna}


def test_secciones_iguales_van_una_vez_y_no_la_del_corte_en_la_zapata():
    (d,), _ = _separar(_columna())
    elegidas = SelectorSeccionesColumna().distintas(d)
    assert [s.letra for s in elegidas] == ["B"]  # la A está bajo la base


def test_si_el_refuerzo_cambia_van_todas_las_secciones_distintas():
    (d,), _ = _separar(_columna(barras=("8#5", "12#5", "8#5")))
    assert [s.letra for s in SelectorSeccionesColumna().distintas(d)] == ["B", "C"]


def test_nivel_que_no_coincide_con_su_cota_se_avisa():
    assert not _separar(_columna())[0][0].niveles_distintos
    assert _separar(_columna(nivel="+6.000"))[0][0].niveles_distintos == ("N+3.00 está acotado como +6.000",)


def test_columna_sin_secciones_es_un_problema_y_no_se_calla():
    h = _columna()
    h.ents = [e for e in h.ents if not e.texto_plano.startswith("Sección")]
    despieces, problemas = _separar(h)
    assert not despieces and "secciones" in problemas[0]


def test_dos_recuadros_en_un_marco():
    h = _columna("C1", prefijo="a")
    h.ents += _columna("C2", prefijo="b", dx=25).ents
    despieces, problemas = _separar(h)
    assert [d.etiqueta for d in despieces] == ["C1", "C2"] and not problemas


def _fuente(nombre, fecha, h):
    m = Marco(nombre, 0, Caja(0, 0, 20, 10), TipoMarco.COLUMNAS, "", tuple(e.id for e in h.ents))
    return FuenteCype(nombre, "", "", fecha, (m,))


def test_una_columna_reexportada_reemplaza_solo_a_esa_columna():
    viejo, nuevo = _columna("C1=C2=C3"), _columna("C2")
    fuentes = [_fuente("EST", 1.0, viejo), _fuente("C2", 2.0, nuevo)]
    elegidos, avisos, _ = SelectorDespiecesColumna(CYPE).elegir(fuentes, {"EST": viejo, "C2": nuevo})
    assert [(x.fuente, x.nombres) for x in elegidos] == [("EST", ("C1", "C3")), ("C2", ("C2",))]
    assert "C2" in avisos[0]


def test_una_seccion_suelta_no_es_un_despiece_danado_pero_se_avisa():
    # EST-0388: el DWG de vigas trae una sección sola, sin recuadro, nombre ni alzado.
    suelta = _Hoja()
    suelta.linea("SECC_HORMIGON", 0, 0, 0.4, 0.4, TipoEntidad.POLILINEA)
    elegidos, avisos, problemas = SelectorDespiecesColumna(CYPE).elegir([_fuente("VCIM", 1.0, suelta)], {"VCIM": suelta})
    assert elegidos == [] and problemas == [] and "sección suelta" in avisos[0]


def test_un_despiece_sin_recuadro_si_es_un_problema():
    roto = _columna()
    roto.ents = [e for e in roto.ents if e.capa != CYPE.capa_recuadro_columna]
    _, _, problemas = SelectorDespiecesColumna(CYPE).elegir([_fuente("COL", 1.0, roto)], {"COL": roto})
    assert problemas


def test_columnas_a_otra_escala_se_detectan_por_sus_secciones():
    cotas = [EntidadDibujo(str(i), TipoEntidad.COTA, "SECC_COTAS", (Punto(0, 1), Punto(0, 0), Punto(0.225, 0)), None, "45") for i in range(4)]
    assert abs(MedidorEscala().factor(cotas) - 2.0) < 1e-9


def _escalera(h, x, titulo):
    h.linea(CYPE.capa_recuadro_escalera, x, 9, x + 8, 10, TipoEntidad.POLILINEA)
    h.linea(CYPE.capa_recuadro_escalera, x, 9, x + 8, 9)
    h.linea(CYPE.capa_recuadro_escalera, x, 0, x + 8, 0)
    h.texto(CYPE.capa_titulo_escalera, x + 4, 9.4, titulo)
    h.texto(CYPE.capa_titulo_escalera, x + 7, 0.1, "Escala 1:50")
    return h.linea("ESC_BARRAS_ARMADURA_LONGITUDINAL", x + 1, 2, x + 5, 6)


def test_dos_escaleras_en_un_marco_se_separan_sin_recuadro():
    h = _Hoja()
    b1, b2 = _escalera(h, 0, "Escalera 1"), _escalera(h, 10, "Escalera 2")
    escaleras, problemas = SeparadorEscaleras(CYPE).separar(h.ents)
    assert not problemas and [e.titulo for e in escaleras] == ["Escalera 1", "Escalera 2"]
    assert b1 in escaleras[0].ids and b2 in escaleras[1].ids and all(len(e.ids) == 2 for e in escaleras)


def test_escalera_con_trazos_fuera_del_recuadro_se_reporta():
    h = _Hoja()
    _escalera(h, 0, "Escalera 1")
    h.linea("ESC_COTAS", 30, 2, 31, 2)
    assert "fuera" in SeparadorEscaleras(CYPE).separar(h.ents)[1][0]
