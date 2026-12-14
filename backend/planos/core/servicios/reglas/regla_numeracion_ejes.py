from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.ejes_dibujados import EjesDibujados
from planos.core.tipos.orientacion import Orientacion
from planos.core.tipos.sentido_numeracion import SentidoNumeracion


class ReglaNumeracionEjes(IReglaVerificable):
    """EJE-04: la familia que pidió el usuario lleva letras y la otra números, y avanzan en el
    sentido pedido (las primas siguen a su eje)."""

    id = "EJE-04"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        num = ctx.numeracion_ejes
        if num is None:
            return ResultadoRegla.de(["No hay numeración de ejes en la solicitud"], 1)
        lector = EjesDibujados()
        fallas, revisados = [], 0
        for b in lector.plantas(ctx):
            ejes, _ = lector.leer(ctx, b)
            for orient in Orientacion:
                familia = sorted((e for e in ejes if e.orientacion is orient and e.nombres), key=lambda e: e.coordenada)
                base = [e.nombres[0].rstrip("'") for e in familia]
                if not base:
                    continue
                revisados += len(base)
                letras = num.usa_letras(orient)
                if letras != all(n.isalpha() for n in base) or (not letras and not all(n.isdigit() for n in base)):
                    fallas.append(f"{b.etiqueta}: ejes {orient.value}es {base}: deben llevar {'letras' if letras else 'números'}")
                    continue
                claves = [n if letras else int(n) for n in base]
                creciente = num.sentido(orient) is SentidoNumeracion.CRECIENTE
                esperado = sorted(claves) if creciente else sorted(claves, reverse=True)
                if claves != esperado:
                    fallas.append(f"{b.etiqueta}: ejes {orient.value}es {base} no siguen el sentido {num.sentido(orient).value}")
        return ResultadoRegla.de(fallas, revisados)
