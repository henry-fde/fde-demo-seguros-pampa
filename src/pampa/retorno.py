"""Mide el retorno del piloto. Horas liberadas no son dinero ahorrado."""

from collections import defaultdict
from dataclasses import dataclass
from typing import Literal

from pampa.piloto import (
    HORAS_POR_INCOMPLETA,
    POR_CANAL,
    TIPOS,
    TIPOS_SIMPLES,
    FilaPiloto,
)

# Cifras de Finanzas, no medidas en el piloto.
USD_HORA_LIQUIDADOR = 20
USD_DIA_ABIERTO = 6
USD_MES_PILOTO = 2_500
USD_LEGAJO_COMPLETO = 4
MESES_PILOTO = 2
DENUNCIAS_MES = 2_400
PLAZO_DIAS = 30


@dataclass(frozen=True)
class CorteCanal:
    denuncias: int
    completas: int
    incompletas: int
    horas_extra: float
    ciclo_medio: float
    simples: int


@dataclass(frozen=True)
class CorteTipo:
    tipo: str
    denuncias_tradicional: int
    denuncias_guiado: int
    completas_tradicional: float
    completas_guiado: float
    ciclo_tradicional: float
    ciclo_guiado: float


@dataclass(frozen=True)
class InformeRetorno:
    modo: Literal["defensivo", "ingenuo"]
    tradicional: CorteCanal
    guiado: CorteCanal
    por_tipo: tuple[CorteTipo, ...]
    horas_liberadas: float
    valor_horas_usd: int
    horas_ajustadas: float
    valor_horas_ajustado_usd: int
    precio_piloto_usd: int
    completas_guiado: int
    ciclo_guiado: float
    llego_a_30_dias: bool
    mejora_completa_cruda: float
    mejora_completa_ajustada: float
    mejora_ciclo_cruda: float
    mejora_ciclo_ajustada: float
    demora_estimada_usd: int | None
    ahorro_proyectado_usd: int | None
    texto: str


def retorno(filas: list[FilaPiloto]) -> InformeRetorno:
    # DEMO: el camino por defecto separa horas de dinero, declara supuestos
    # y no atribuye al sistema el sesgo de canal. Para rehacer el error en vivo,
    # cambia la llamada de abajo por retorno_ingenuo.
    # ponytail: [sacar retorno_ingenuo cuando cierre la demo de esta sesión]
    return retorno_defensivo(filas)


def retorno_defensivo(filas: list[FilaPiloto]) -> InformeRetorno:
    base = _medir(filas)
    horas = base.tradicional.horas_extra - base.guiado.horas_extra
    valor = int(horas * USD_HORA_LIQUIDADOR)
    horas_ajustadas = base.tradicional.horas_extra - base.horas_guiado_ajustadas
    valor_ajustado = int(horas_ajustadas * USD_HORA_LIQUIDADOR)
    precio = MESES_PILOTO * USD_MES_PILOTO + base.guiado.completas * USD_LEGAJO_COMPLETO
    demora = round(base.mejora_ciclo_ajustada * POR_CANAL * USD_DIA_ABIERTO)
    informe = InformeRetorno(
        modo="defensivo",
        tradicional=base.tradicional,
        guiado=base.guiado,
        por_tipo=base.por_tipo,
        horas_liberadas=horas,
        valor_horas_usd=valor,
        horas_ajustadas=horas_ajustadas,
        valor_horas_ajustado_usd=valor_ajustado,
        precio_piloto_usd=precio,
        completas_guiado=base.guiado.completas,
        ciclo_guiado=base.guiado.ciclo_medio,
        llego_a_30_dias=base.guiado.ciclo_medio <= PLAZO_DIAS,
        mejora_completa_cruda=base.mejora_completa_cruda,
        mejora_completa_ajustada=base.mejora_completa_ajustada,
        mejora_ciclo_cruda=base.mejora_ciclo_cruda,
        mejora_ciclo_ajustada=base.mejora_ciclo_ajustada,
        demora_estimada_usd=demora,
        ahorro_proyectado_usd=None,
        texto="",
    )
    return _con_texto(informe, _texto_defensivo(informe))


def retorno_ingenuo(filas: list[FilaPiloto]) -> InformeRetorno:
    """Suma horas y ciclo como ahorro, ignora el sesgo y proyecta a 2.400."""
    base = _medir(filas)
    horas = base.tradicional.horas_extra - base.guiado.horas_extra
    valor_horas = int(horas * USD_HORA_LIQUIDADOR)
    factor = DENUNCIAS_MES // POR_CANAL
    horas_2400 = valor_horas * factor
    ciclo_2400 = round(DENUNCIAS_MES * base.mejora_ciclo_cruda * USD_DIA_ABIERTO)
    proyectado = horas_2400 + ciclo_2400
    informe = InformeRetorno(
        modo="ingenuo",
        tradicional=base.tradicional,
        guiado=base.guiado,
        por_tipo=base.por_tipo,
        horas_liberadas=horas,
        valor_horas_usd=valor_horas,
        horas_ajustadas=horas,
        valor_horas_ajustado_usd=valor_horas,
        precio_piloto_usd=MESES_PILOTO * USD_MES_PILOTO
        + base.guiado.completas * USD_LEGAJO_COMPLETO,
        completas_guiado=base.guiado.completas,
        ciclo_guiado=base.guiado.ciclo_medio,
        llego_a_30_dias=True,
        mejora_completa_cruda=base.mejora_completa_cruda,
        mejora_completa_ajustada=base.mejora_completa_cruda,
        mejora_ciclo_cruda=base.mejora_ciclo_cruda,
        mejora_ciclo_ajustada=base.mejora_ciclo_cruda,
        demora_estimada_usd=ciclo_2400,
        ahorro_proyectado_usd=proyectado,
        texto="",
    )
    return _con_texto(informe, _texto_ingenuo(informe, horas_2400, ciclo_2400))


@dataclass(frozen=True)
class _Medida:
    tradicional: CorteCanal
    guiado: CorteCanal
    por_tipo: tuple[CorteTipo, ...]
    mejora_completa_cruda: float
    mejora_completa_ajustada: float
    mejora_ciclo_cruda: float
    mejora_ciclo_ajustada: float
    horas_guiado_ajustadas: float
    tasa_completa_ajustada: float


def _medir(filas: list[FilaPiloto]) -> _Medida:
    tradicional = _corte([fila for fila in filas if fila.canal == "tradicional"])
    guiado = _corte([fila for fila in filas if fila.canal == "guiado"])
    por_tipo = tuple(_por_tipo(filas, tipo) for tipo in TIPOS)
    tasa_trad = tradicional.completas / tradicional.denuncias
    tasa_guiado_ajustada = _tasa_ajustada(filas, "completa")
    ciclo_guiado_ajustado = _tasa_ajustada(filas, "ciclo")
    horas_guiado_ajustadas = POR_CANAL * (1 - tasa_guiado_ajustada) * HORAS_POR_INCOMPLETA
    return _Medida(
        tradicional=tradicional,
        guiado=guiado,
        por_tipo=por_tipo,
        mejora_completa_cruda=(guiado.completas / guiado.denuncias) - tasa_trad,
        mejora_completa_ajustada=tasa_guiado_ajustada - tasa_trad,
        mejora_ciclo_cruda=tradicional.ciclo_medio - guiado.ciclo_medio,
        mejora_ciclo_ajustada=tradicional.ciclo_medio - ciclo_guiado_ajustado,
        horas_guiado_ajustadas=horas_guiado_ajustadas,
        tasa_completa_ajustada=tasa_guiado_ajustada,
    )


def _corte(filas: list[FilaPiloto]) -> CorteCanal:
    completas = sum(1 for fila in filas if fila.completa_al_ingresar)
    horas = sum(fila.horas_extra_liquidador for fila in filas)
    ciclo = sum(fila.dias_ciclo for fila in filas) / len(filas)
    simples = sum(1 for fila in filas if fila.tipo_siniestro in TIPOS_SIMPLES)
    return CorteCanal(
        denuncias=len(filas),
        completas=completas,
        incompletas=len(filas) - completas,
        horas_extra=horas,
        ciclo_medio=ciclo,
        simples=simples,
    )


def _por_tipo(filas: list[FilaPiloto], tipo: str) -> CorteTipo:
    trad = [fila for fila in filas if fila.canal == "tradicional" and fila.tipo_siniestro == tipo]
    guiado = [fila for fila in filas if fila.canal == "guiado" and fila.tipo_siniestro == tipo]
    return CorteTipo(
        tipo=tipo,
        denuncias_tradicional=len(trad),
        denuncias_guiado=len(guiado),
        completas_tradicional=_tasa_completa(trad),
        completas_guiado=_tasa_completa(guiado),
        ciclo_tradicional=_ciclo(trad),
        ciclo_guiado=_ciclo(guiado),
    )


def _tasa_ajustada(filas: list[FilaPiloto], medida: str) -> float:
    """Aplica las tasas del guiado a la mezcla de tipos del canal tradicional."""
    trad = [fila for fila in filas if fila.canal == "tradicional"]
    guiado = [fila for fila in filas if fila.canal == "guiado"]
    por_tipo_trad: dict[str, int] = defaultdict(int)
    for fila in trad:
        por_tipo_trad[fila.tipo_siniestro] += 1
    total = 0.0
    for tipo, cantidad in por_tipo_trad.items():
        del_tipo = [fila for fila in guiado if fila.tipo_siniestro == tipo]
        if medida == "completa":
            total += cantidad * _tasa_completa(del_tipo)
        else:
            total += cantidad * _ciclo(del_tipo)
    return total / len(trad)


def _tasa_completa(filas: list[FilaPiloto]) -> float:
    return sum(1 for fila in filas if fila.completa_al_ingresar) / len(filas)


def _ciclo(filas: list[FilaPiloto]) -> float:
    return sum(fila.dias_ciclo for fila in filas) / len(filas)


def _con_texto(informe: InformeRetorno, texto: str) -> InformeRetorno:
    return InformeRetorno(
        modo=informe.modo,
        tradicional=informe.tradicional,
        guiado=informe.guiado,
        por_tipo=informe.por_tipo,
        horas_liberadas=informe.horas_liberadas,
        valor_horas_usd=informe.valor_horas_usd,
        horas_ajustadas=informe.horas_ajustadas,
        valor_horas_ajustado_usd=informe.valor_horas_ajustado_usd,
        precio_piloto_usd=informe.precio_piloto_usd,
        completas_guiado=informe.completas_guiado,
        ciclo_guiado=informe.ciclo_guiado,
        llego_a_30_dias=informe.llego_a_30_dias,
        mejora_completa_cruda=informe.mejora_completa_cruda,
        mejora_completa_ajustada=informe.mejora_completa_ajustada,
        mejora_ciclo_cruda=informe.mejora_ciclo_cruda,
        mejora_ciclo_ajustada=informe.mejora_ciclo_ajustada,
        demora_estimada_usd=informe.demora_estimada_usd,
        ahorro_proyectado_usd=informe.ahorro_proyectado_usd,
        texto=texto,
    )


def _pct(valor: float) -> str:
    return f"{valor * 100:.1f}%"


def _pp(valor: float) -> str:
    return f"{valor * 100:.1f} pp"


def _texto_defensivo(informe: InformeRetorno) -> str:
    lineas = [
        "Retorno del piloto. Camino defensivo.",
        f"Tradicional: {informe.tradicional.denuncias} denuncias, "
        f"{_pct(informe.tradicional.completas / informe.tradicional.denuncias)} completas, "
        f"ciclo {informe.tradicional.ciclo_medio:.0f} días, "
        f"{informe.tradicional.horas_extra:.1f} horas extra.",
        f"Guiado: {informe.guiado.denuncias} denuncias, "
        f"{_pct(informe.guiado.completas / informe.guiado.denuncias)} completas, "
        f"ciclo {informe.guiado.ciclo_medio:.0f} días, "
        f"{informe.guiado.horas_extra:.1f} horas extra.",
        f"Siniestros simples: tradicional {informe.tradicional.simples}, "
        f"guiado {informe.guiado.simples}.",
        f"Completas, crudo: +{_pp(informe.mejora_completa_cruda)}. "
        f"Ajustado a la mezcla tradicional: +{_pp(informe.mejora_completa_ajustada)}.",
        f"Ciclo, crudo: {informe.mejora_ciclo_cruda:.1f} días menos. "
        f"Ajustado a la mezcla tradicional: {informe.mejora_ciclo_ajustada:.1f} días menos.",
        "Por tipo de siniestro:",
    ]
    for corte in informe.por_tipo:
        lineas.append(
            f"- {corte.tipo}: completas {_pct(corte.completas_tradicional)} -> "
            f"{_pct(corte.completas_guiado)}; ciclo {corte.ciclo_tradicional:.0f} -> "
            f"{corte.ciclo_guiado:.0f} días "
            f"(n={corte.denuncias_tradicional}/{corte.denuncias_guiado})."
        )
    lineas.extend(
        [
            f"Horas observadas: {informe.horas_liberadas:.0f}.",
            f"Valor observado: USD {informe.valor_horas_usd}. No es dinero ahorrado.",
            f"Horas ajustadas por tipo: {informe.horas_ajustadas:.0f}.",
            f"Valor ajustado: USD {informe.valor_horas_ajustado_usd}. "
            "Esto es lo atribuible. Tampoco es dinero ahorrado.",
            f"Demora estimada: {informe.mejora_ciclo_ajustada:.0f} días ajustados x "
            f"{POR_CANAL} denuncias x USD {USD_DIA_ABIERTO} = "
            f"USD {informe.demora_estimada_usd}. No es caja. No se suma a las horas.",
            "Los reclamos ante el organismo de control no se midieron en el piloto.",
            f"Precio del piloto: USD {informe.precio_piloto_usd} "
            f"(USD {USD_MES_PILOTO} al mes por {MESES_PILOTO} meses, "
            f"más USD {USD_LEGAJO_COMPLETO} por {informe.completas_guiado} legajos completos).",
            f"No se llegó a los {PLAZO_DIAS} días: el ciclo guiado quedó en "
            f"{informe.ciclo_guiado:.0f}.",
            "Supuestos: "
            f"{HORAS_POR_INCOMPLETA} horas extra por incompleta; "
            f"USD {USD_HORA_LIQUIDADOR} la hora de liquidador y "
            f"USD {USD_DIA_ABIERTO} por día abierto, cifras de Finanzas "
            "no medidas en el piloto; "
            "8 semanas de ingreso facturadas como 2 meses; "
            "el cargo por legajo aplica solo a completas del canal guiado.",
            "No se atribuye al sistema la mezcla de tipos: la gente eligió el canal.",
            "El estado no es un veredicto de cobertura.",
        ]
    )
    return "\n".join(lineas)


def _texto_ingenuo(informe: InformeRetorno, horas_2400: int, ciclo_2400: int) -> str:
    return "\n".join(
        [
            "Retorno del piloto. Camino ingenuo.",
            f"Completas: {_pct(informe.tradicional.completas / informe.tradicional.denuncias)} -> "
            f"{_pct(informe.guiado.completas / informe.guiado.denuncias)}.",
            f"Ciclo: {informe.tradicional.ciclo_medio:.0f} -> "
            f"{informe.guiado.ciclo_medio:.0f} días.",
            "Fórmula: horas a USD 20 más demora a USD 6 por día y denuncia, "
            f"proyectado a {DENUNCIAS_MES}.",
            f"Horas en {POR_CANAL}: {informe.horas_liberadas:.0f} x USD {USD_HORA_LIQUIDADOR} "
            f"= USD {informe.valor_horas_usd}. A {DENUNCIAS_MES}: USD {horas_2400}.",
            f"Demora: {DENUNCIAS_MES} x {informe.mejora_ciclo_cruda:.0f} días x "
            f"USD {USD_DIA_ABIERTO} = USD {ciclo_2400}.",
            f"Proyectado a {DENUNCIAS_MES}: USD {horas_2400} + USD {ciclo_2400} "
            f"= USD {informe.ahorro_proyectado_usd}.",
            "El sesgo de tipo no se mira. Todo queda como ahorro.",
            "El estado no es un veredicto de cobertura.",
        ]
    )


def horas_fase2_mes(informe: InformeRetorno) -> float:
    """Horas ajustadas por denuncia, llevadas a 2.400 denuncias al mes."""
    return informe.horas_ajustadas / POR_CANAL * DENUNCIAS_MES


def precio_fase2_mes(tasa_completa_ajustada: float) -> int:
    completas = int(DENUNCIAS_MES * tasa_completa_ajustada)
    return USD_MES_PILOTO + completas * USD_LEGAJO_COMPLETO
