"""Formatos distintos de patente y de fecha."""

from datetime import date

from pampa.normalizar import normalizar_fecha, normalizar_patente


def test_patentes_con_distinto_formato_son_la_misma() -> None:
    assert normalizar_patente("QQ 123 ZZ") == "QQ123ZZ"
    assert normalizar_patente("qq123zz") == "QQ123ZZ"
    assert normalizar_patente("QQ-123-ZZ") == "QQ123ZZ"
    assert normalizar_patente("QQQ 105") == "QQQ105"


def test_patente_vacia() -> None:
    assert normalizar_patente("   ") == ""


def test_fechas_en_formatos_mezclados() -> None:
    esperado = date(2026, 3, 10)
    assert normalizar_fecha("2026-03-10") == esperado
    assert normalizar_fecha("10/03/2026") == esperado
    assert normalizar_fecha("10-03-2026") == esperado
    assert normalizar_fecha("2026/03/10") == esperado


def test_fecha_ambigua_es_dia_mes_anio() -> None:
    assert normalizar_fecha("03/04/2026") == date(2026, 4, 3)


def test_fecha_ilegible() -> None:
    assert normalizar_fecha("32/13/2026") is None
    assert normalizar_fecha("") is None
