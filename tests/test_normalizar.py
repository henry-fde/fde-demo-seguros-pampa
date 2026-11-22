"""Formatos distintos de patente y de fecha."""

from datetime import date

from pampa.normalizar import leer_fecha_dicha, normalizar_fecha, normalizar_patente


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


def test_fecha_dicha_en_los_formatos_de_una_persona() -> None:
    esperado = date(2026, 4, 3)
    for texto in ("3 de abril de 2026", "03/04/2026", "3-4-2026", "2026-04-03"):
        leida = leer_fecha_dicha(texto)
        assert leida.motivo == "ok"
        assert leida.fecha == esperado


def test_fecha_sin_anio_no_se_inventa() -> None:
    leida = leer_fecha_dicha("3 de abril")
    assert leida.motivo == "falta_anio"
    assert leida.fecha is None


def test_fecha_ambigua_o_invalida() -> None:
    assert leer_fecha_dicha("3/4/26").motivo == "ambigua"
    assert leer_fecha_dicha("32 de abril de 2026").motivo == "invalida"
    assert leer_fecha_dicha("31/04/2026").motivo == "invalida"


def test_fecha_relativa_cuenta_desde_el_dia_que_le_pasan() -> None:
    hoy = date(2026, 11, 22)
    assert leer_fecha_dicha("hoy", hoy).fecha == hoy
    assert leer_fecha_dicha("ayer", hoy).fecha == date(2026, 11, 21)
    assert leer_fecha_dicha("anteayer", hoy).fecha == date(2026, 11, 20)
    assert leer_fecha_dicha("hace 1 día", hoy).fecha == date(2026, 11, 21)
    assert leer_fecha_dicha("hace un día", hoy).fecha == date(2026, 11, 21)
    assert leer_fecha_dicha("Hace diez días.", hoy).fecha == date(2026, 11, 12)
    assert leer_fecha_dicha("hace 10 dias", hoy).fecha == date(2026, 11, 12)
    assert leer_fecha_dicha("hace siete días", hoy).fecha == date(2026, 11, 15)


def test_fecha_relativa_fuera_de_rango_no_se_calcula() -> None:
    hoy = date(2026, 11, 22)
    for texto in ("hace 11 días", "hace 0 días", "hace once días", "ayer"):
        leida = leer_fecha_dicha(texto, hoy if texto != "ayer" else None)
        assert leida.motivo == "invalida"
        assert leida.fecha is None
