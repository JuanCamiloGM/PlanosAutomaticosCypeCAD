from __future__ import annotations

from planos.core.contratos.i_regla_verificable import IReglaVerificable
from planos.core.modelos.contexto_ejecucion import ContextoEjecucion
from planos.core.modelos.resultado_regla import ResultadoRegla
from planos.core.servicios.reglas.geometria_basica import GeometriaBasica
from planos.core.servicios.reglas.rectangulos_zapata import RectangulosZapata
from planos.core.tipos.tipo_entidad import TipoEntidad


class ReglaAchuradoZapatas(IReglaVerificable):
    """CIM-02: cada zapata tiene su propio achurado AR-CONC escala 0.003 en ACHURADO FUERTE."""

    id = "CIM-02"
    CAPA = "ACHURADO FUERTE"

    def verificar(self, ctx: ContextoEjecucion) -> ResultadoRegla:
        lector = RectangulosZapata()
        cfg = ctx.configuracion.zapatas
        firma = f"{cfg.patron_achurado}@{round(cfg.escala_achurado, 6)}".upper()
        achurados = [e for e in lector.entidades_planta(ctx) if e.tipo is TipoEntidad.ACHURADO and e.capa == self.CAPA and e.caja]
        fallas = []
        contornos = lector.contornos(ctx)
        for z in contornos:
            if not any((a.texto or "").upper() == firma and GeometriaBasica.iguales(a.caja, z.caja, 0.01) for a in achurados):
                fallas.append(f"Zapata en ({z.caja.centro.x:.2f}, {z.caja.centro.y:.2f}) sin achurado {firma} propio")
        return ResultadoRegla.de(fallas, len(contornos))
