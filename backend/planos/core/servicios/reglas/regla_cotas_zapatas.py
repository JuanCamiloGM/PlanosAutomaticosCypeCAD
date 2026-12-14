from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.rectangulos_zapata import RectangulosZapata
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaCotasZapatas(IReglaVerificable):
    """CIM-03: cada zapata tiene una cota de su ancho y una de su largo (capa de cotas)."""

    id = "CIM-03"
    CERCA = 1.5

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = RectangulosZapata()
        cotas = [e for e in lector.entidades_planta(ctx) if e.tipo is TipoEntidad.COTA and e.capa == ctx.configuracion.capa_cotas]
        fallas = []
        contornos = lector.contornos(ctx)
        for z in contornos:
            cerca = [c for c in cotas if c.caja and c.caja.se_solapa(z.caja.ampliada(self.CERCA))]
            ancho = any(self._mide(c, horizontal=True, valor=z.caja.ancho) for c in cerca)
            largo = any(self._mide(c, horizontal=False, valor=z.caja.alto) for c in cerca)
            if not (ancho and largo):
                faltan = [n for n, ok in (("ancho", ancho), ("largo", largo)) if not ok]
                fallas.append(f"Zapata {z.caja.ancho:.2f}x{z.caja.alto:.2f} en ({z.caja.centro.x:.2f}, {z.caja.centro.y:.2f}) sin cota de {', '.join(faltan)}")
        return ResultadoRegla.de(fallas, len(contornos))

    @staticmethod
    def _mide(c: EntidadDibujo, horizontal: bool, valor: float) -> bool:
        if len(c.puntos) < 3:
            return False
        p1, p2 = c.puntos[1], c.puntos[2]
        medida = abs(p1.x - p2.x) if horizontal else abs(p1.y - p2.y)
        direccion_ok = abs((c.rotacion % 180) - (0 if horizontal else 90)) < 1
        return direccion_ok and abs(medida - valor) < 0.01
