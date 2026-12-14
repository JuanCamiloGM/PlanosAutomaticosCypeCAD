from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.caja import Caja
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.entidad_dibujo import EntidadDibujo
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.tipos.origen_entidad import OrigenEntidad
from planos.core.tipos.tipo_bloque import TipoBloque


class ReglaTextosSinMontar(IReglaVerificable):
    """TXT-01: los textos que escribe el programa en plantas no se montan sobre otros textos
    (de CYPE o del propio programa)."""

    id = "TXT-01"
    SOLAPE = 0.25  # fracción del texto menor que puede tapar otro texto

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        propias = {t.id_salida for t in ctx.salida.trazabilidad() if t.origen is OrigenEntidad.AGENTE}
        fallas, revisados = [], 0
        for b in ctx.bloques_de(TipoBloque.PLANTA_PISO, TipoBloque.PLANTA_CIMENTACION):
            textos = [(e, self._caja(e)) for e in ctx.salida.entidades(ids=b.ids) if e.tipo.es_texto and (e.texto or "").strip()]
            nuestros = [(e, c) for e, c in textos if e.id in propias]
            revisados += len(nuestros)
            montados = set()
            for e, c in nuestros:
                for o, co in textos:
                    if o.id != e.id and GeometriaBasica.solape(c, co) > self.SOLAPE:
                        montados.add(e.id)
                        break
            if montados:
                ejemplos = [e.texto_plano[:20] for e, _ in nuestros if e.id in montados][:5]
                fallas.append(f"{b.etiqueta}: {len(montados)} textos montados sobre otros (p. ej. {ejemplos})")
        return ResultadoRegla.de(fallas, revisados)

    @staticmethod
    def _caja(e: EntidadDibujo) -> Caja:
        """La caja del texto; si el dibujo no la da con área, se estima por la altura y el largo."""
        if e.caja is not None and e.caja.ancho > 1e-6 and e.caja.alto > 1e-6:
            return e.caja
        h = e.altura or 0.1
        largo = 0.6 * h * max(1, len(e.texto_plano))
        q = e.puntos[0]
        vertical = abs((e.rotacion % 180) - 90) < 1
        ancho, alto = (h, largo) if vertical else (largo, h)
        return Caja(q.x - ancho / 2, q.y - alto / 2, q.x + ancho / 2, q.y + alto / 2)
