from dataclasses import dataclass, field

from planos.core.modelos.caja import Caja
from planos.core.modelos.transformacion import Transformacion
from planos.core.tipos.tipo_bloque import TipoBloque


@dataclass
class Bloque:
    """Grupo de entidades del dibujo de salida que se mueve como una unidad rígida.

    'transformacion' es la acumulada desde las coordenadas del DWG de CYPE de origen
    (marco 'marco_origen'); sirve para ubicar en el bloque datos leídos de la fuente.
    """

    id: str
    tipo: TipoBloque
    ids: list[str]
    caja: Caja
    etiqueta: str
    orden: tuple = field(default_factory=tuple)
    piso: int | None = None
    hoja: int | None = None
    marco_origen: str = ""
    transformacion: Transformacion = field(default_factory=Transformacion)
    grupo: str = ""
    ancla: float = 0.0  # distancia del borde superior al eje de la viga (despieces de vigas)
