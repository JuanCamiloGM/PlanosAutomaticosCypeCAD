from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Iterable

from planos.core.modelos.caja import Caja
from planos.core.modelos.def_capa import DefCapa
from planos.core.modelos.def_estilo_cota import DefEstiloCota
from planos.core.modelos.def_estilo_texto import DefEstiloTexto
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.punto import Punto
from planos.core.modelos.registro_traza import RegistroTraza
from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.alineacion_texto import AlineacionTexto


class IDocumentoDibujo(ABC):
    """Dibujo CAD. Lectura libre; escritura solo por estas operaciones, que dejan trazabilidad.

    Regla de integridad: una entidad que vino de CYPE solo puede importarse y transformarse
    de forma rígida. No existe ninguna operación para editar su contenido.
    """

    @property
    @abstractmethod
    def nombre(self) -> str: ...

    @abstractmethod
    def entidades(
        self,
        capas: Iterable[str] | None = None,
        caja: Caja | None = None,
        ids: Iterable[str] | None = None,
    ) -> list[EntidadDibujo]: ...

    @abstractmethod
    def caja_de(self, ids: Iterable[str]) -> Caja | None: ...

    @abstractmethod
    def capas_presentes(self) -> set[str]: ...

    @abstractmethod
    def asegurar_capa(self, capa: DefCapa) -> None: ...

    @abstractmethod
    def asegurar_estilo_texto(self, estilo: DefEstiloTexto) -> None: ...

    @abstractmethod
    def asegurar_estilo_cota(self, estilo: DefEstiloCota) -> None: ...

    @abstractmethod
    def importar(
        self, origen: IDocumentoDibujo, ids: Iterable[str], transformacion: Transformacion
    ) -> list[str]:
        """Copia entidades de CYPE desde otro documento aplicando una transformación rígida."""

    @abstractmethod
    def transformar(self, ids: Iterable[str], transformacion: Transformacion) -> None:
        """Aplica una transformación rígida (mover, espejo). Rechaza cualquier otra."""

    @abstractmethod
    def estirar_vertical(
        self, ids_mover: Iterable[str], ids_elasticos: Iterable[str], y_corte: float, dy: float
    ) -> None:
        """STRETCH vertical: mueve en bloque 'ids_mover' (lo que está debajo del corte) una
        distancia dy y alarga o acorta las líneas verticales 'ids_elasticos' que cruzan el corte.
        Nada más cambia de forma; los textos y valores de cota no se tocan."""

    @abstractmethod
    def comenzar_paso(self, nombre: str) -> None:
        """Todo lo que se haga desde ahora queda registrado a nombre de este paso."""

    @abstractmethod
    def revertir_paso(self, nombre: str) -> int:
        """Deshace todo lo que hizo un paso (crear, importar, mover, estirar). Devuelve cuántas
        operaciones se deshicieron. Nunca toca los DWG de CYPE."""

    @abstractmethod
    def eliminar_propias(self, ids: Iterable[str], autor: str) -> None:
        """Borra entidades creadas por el mismo agente. Nunca borra entidades de CYPE."""

    @abstractmethod
    def agregar_linea(self, a: Punto, b: Punto, capa: str, autor: str) -> str: ...

    @abstractmethod
    def agregar_polilinea(
        self, puntos: list[Punto], capa: str, autor: str, cerrada: bool = False, ancho: float = 0.0
    ) -> str: ...

    @abstractmethod
    def agregar_circulo(self, centro: Punto, radio: float, capa: str, autor: str) -> str: ...

    @abstractmethod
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
    ) -> str: ...

    @abstractmethod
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
        """`fondo`: enmascara lo que queda detrás (fondo del dibujo), como los títulos de la plantilla."""

    @abstractmethod
    def agregar_achurado(
        self, contorno: list[Punto], patron: str, escala: float, capa: str, autor: str
    ) -> str: ...

    @abstractmethod
    def agregar_achurado_circular(
        self, centro: Punto, radio: float, patron: str, escala: float, capa: str, autor: str
    ) -> str: ...

    @abstractmethod
    def agregar_cota_lineal(
        self,
        p1: Punto,
        p2: Punto,
        ubicacion: Punto,
        angulo: float,
        estilo: str,
        capa: str,
        autor: str,
        texto_en: Punto | None = None,
    ) -> str:
        """Cota lineal medida entre p1 y p2 en la dirección 'angulo' (0 = horizontal, 90 = vertical).
        `texto_en`: si la medida no cabe entre sus líneas, el texto va en ese punto con línea guía."""

    @abstractmethod
    def trazabilidad(self) -> list[RegistroTraza]: ...

    @abstractmethod
    def no_importadas(self) -> list[str]:
        """Entidades de CYPE que no se pudieron copiar (tipo no soportado). Deben ir al reporte."""

    @abstractmethod
    def aplicar_fuentes(self, estilos: Iterable[DefEstiloTexto]) -> list[str]:
        """Pone la fuente de la plantilla a los estilos de texto que ya existen. No toca textos."""

    @abstractmethod
    def propiedades_capas(self) -> dict[str, DefCapa]:
        """Color, tipo y grosor de línea de cada capa del dibujo (solo lectura)."""

    @abstractmethod
    def aplicar_propiedades_capas(self, capas: Iterable[DefCapa]) -> list[str]:
        """Da a las capas que ya existen el color, tipo y grosor de línea indicados (la plantilla
        del usuario). No toca entidades. Devuelve las capas cambiadas."""

    @abstractmethod
    def eliminar_capas_vacias(self) -> list[str]:
        """Quita las capas que no tienen ninguna entidad (sin basura en el plano). Devuelve sus nombres."""

    @abstractmethod
    def guardar(self, ruta: str) -> None: ...
