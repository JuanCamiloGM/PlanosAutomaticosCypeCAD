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
    def eliminar_propias(self, ids: Iterable[str], autor: str) -> None:
        """Borra entidades creadas por el mismo agente. Nunca borra entidades de CYPE."""

    @abstractmethod
    def agregar_linea(self, a: Punto, b: Punto, capa: str, autor: str) -> str: ...

    @abstractmethod
    def agregar_polilinea(
        self, puntos: list[Punto], capa: str, autor: str, cerrada: bool = False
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
    ) -> str: ...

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
    ) -> str:
        """Cota lineal medida entre p1 y p2 en la dirección 'angulo' (0 = horizontal, 90 = vertical)."""

    @abstractmethod
    def trazabilidad(self) -> list[RegistroTraza]: ...

    @abstractmethod
    def no_importadas(self) -> list[str]:
        """Entidades de CYPE que no se pudieron copiar (tipo no soportado). Deben ir al reporte."""

    @abstractmethod
    def guardar(self, ruta: str) -> None: ...
