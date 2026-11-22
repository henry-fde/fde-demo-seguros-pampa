"""Señales para que una persona revise. No deciden la cobertura."""

from datetime import date

from pampa.modelos import Denuncia, Poliza, SenalRevision
from pampa.normalizar import normalizar_fecha, normalizar_patente

# DEMO: umbrales de diseño, no son cifras del caso de Seguros Pampa.
# Para rehacerlos en vivo, cambia estos números. No los conviertas en un veredicto.
# ponytail: [afinarlos con Fraude cuando haya un histórico real]
DIAS_DENUNCIA_TARDIA = 60
DIAS_CERCA_DEL_INICIO = 7
DIAS_POLIZA_NUEVA = 15
MINIMO_DENUNCIAS_DE_LA_POLIZA = 2


def calcular_senales(
    denuncia: Denuncia,
    poliza: Poliza | None,
    denuncias_de_la_muestra: list[Denuncia],
) -> list[SenalRevision]:
    # DEMO: las señales salen de la muestra que ya existe. No consultan otro sistema.
    fecha_siniestro = normalizar_fecha(denuncia.fecha_siniestro)
    fecha_denuncia = normalizar_fecha(denuncia.fecha_denuncia)
    senales: list[SenalRevision] = []
    if fecha_siniestro is not None and fecha_denuncia is not None:
        tardia = _denuncia_tardia(fecha_siniestro, fecha_denuncia)
        if tardia is not None:
            senales.append(tardia)
    if poliza is not None and fecha_siniestro is not None:
        desde = normalizar_fecha(poliza.vigencia_desde)
        if desde is not None:
            cerca = _cerca_del_inicio(desde, fecha_siniestro)
            if cerca is not None:
                senales.append(cerca)
            robo = _robo_con_poliza_nueva(denuncia.tipo, desde, fecha_siniestro)
            if robo is not None:
                senales.append(robo)
        igual = _patente_igual(poliza, denuncia)
        if igual is not None:
            senales.append(igual)
        varias = _varias_denuncias(poliza.numero, denuncias_de_la_muestra)
        if varias is not None:
            senales.append(varias)
    return senales


def _denuncia_tardia(fecha_siniestro: date, fecha_denuncia: date) -> SenalRevision | None:
    dias = (fecha_denuncia - fecha_siniestro).days
    if dias <= DIAS_DENUNCIA_TARDIA:
        return None
    return SenalRevision(
        codigo="denuncia_tardia",
        descripcion="Revisar: pasaron muchos días entre el siniestro y la denuncia.",
        dato=f"{fecha_siniestro.isoformat()} y {fecha_denuncia.isoformat()}, {dias} días",
    )


def _cerca_del_inicio(desde: date, fecha_siniestro: date) -> SenalRevision | None:
    dias = (fecha_siniestro - desde).days
    if dias < 0 or dias > DIAS_CERCA_DEL_INICIO:
        return None
    return SenalRevision(
        codigo="siniestro_cerca_del_inicio",
        descripcion="Revisar: el siniestro está muy cerca del inicio de la vigencia.",
        dato=f"vigencia {desde.isoformat()}, siniestro {fecha_siniestro.isoformat()}",
    )


def _patente_igual(poliza: Poliza, denuncia: Denuncia) -> SenalRevision | None:
    if denuncia.tercero is None:
        return None
    asegurado = normalizar_patente(poliza.patente)
    tercero = normalizar_patente(denuncia.tercero.patente)
    if not asegurado or asegurado != tercero:
        return None
    return SenalRevision(
        codigo="patente_igual_a_la_del_asegurado",
        descripcion="Revisar: la patente del tercero es la misma que la del asegurado.",
        dato=asegurado,
    )


def _varias_denuncias(numero: str, denuncias: list[Denuncia]) -> SenalRevision | None:
    cantidad = sum(1 for denuncia in denuncias if denuncia.poliza_id == numero)
    if cantidad < MINIMO_DENUNCIAS_DE_LA_POLIZA:
        return None
    return SenalRevision(
        codigo="varias_denuncias_de_la_poliza",
        descripcion="Revisar: la póliza ya tiene varias denuncias en la muestra.",
        dato=f"{cantidad} denuncias",
    )


def _robo_con_poliza_nueva(tipo: str, desde: date, fecha_siniestro: date) -> SenalRevision | None:
    if tipo != "robo_total":
        return None
    dias = (fecha_siniestro - desde).days
    if dias < 0 or dias > DIAS_POLIZA_NUEVA:
        return None
    return SenalRevision(
        codigo="robo_total_poliza_nueva",
        descripcion="Revisar: es un robo total y la póliza es nueva.",
        dato=f"robo el {fecha_siniestro.isoformat()}, vigencia desde {desde.isoformat()}",
    )
