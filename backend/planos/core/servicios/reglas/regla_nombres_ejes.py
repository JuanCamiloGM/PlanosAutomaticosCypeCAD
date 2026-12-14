from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.ejes_dibujados import EjesDibujados


class ReglaNombresEjes(IReglaVerificable):
    """EJE-02: cada eje tiene su burbuja con nombre en ambos extremos, con el mismo nombre."""

    id = "EJE-02"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = EjesDibujados()
        fallas, revisados = [], 0
        for b in lector.plantas(ctx):
            ejes, _ = lector.leer(ctx, b)
            revisados += len(ejes)
            for e in ejes:
                nombres = [n for n in e.nombres if n]
                if len(nombres) != 2 or nombres[0] != nombres[1]:
                    fallas.append(f"{b.etiqueta}: eje en {e.coordenada:.2f} con nombres {e.nombres} (deben ser 2 iguales)")
        return ResultadoRegla.de(fallas, revisados)
