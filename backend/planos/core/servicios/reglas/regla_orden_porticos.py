from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.filas_vigas import FilasVigas


class ReglaOrdenPorticos(IReglaVerificable):
    """VIG-02: en cada fila los pórticos van en orden ascendente de izquierda a derecha, y cada
    fila empieza con un pórtico mayor que el que empieza la fila anterior. (Como en la entrega de
    referencia EST-0386 E6: un pórtico corto puede completar el final de una fila.)"""

    id = "VIG-02"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        fallas, revisados = [], 0
        inicio_anterior: dict[int, tuple] = {}
        for fila in FilasVigas().filas(ctx):
            hoja = fila[0][0].hoja
            nombre = ctx.hojas[hoja].nombre
            bloques = [p[0] for p in fila]
            revisados += len(bloques)
            for a, b in zip(bloques, bloques[1:]):
                if b.orden < a.orden:
                    fallas.append(f"{nombre}: en una fila '{self._corto(b)}' va después de '{self._corto(a)}'")
            previo = inicio_anterior.get(hoja)
            if previo is not None and bloques[0].orden < previo[0]:
                fallas.append(f"{nombre}: la fila que empieza con '{self._corto(bloques[0])}' va después de la que empieza con '{previo[1]}'")
            inicio_anterior[hoja] = (bloques[0].orden, self._corto(bloques[0]))
        return ResultadoRegla.de(fallas, revisados)

    @staticmethod
    def _corto(b) -> str:
        return b.etiqueta.split(" (")[0]
