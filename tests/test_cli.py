"""Contrato de la CLI."""

import re
from datetime import date
from pathlib import Path

import pytest

from pampa.cli import ejecutar, formatear_comparacion
from pampa.guiar import comparar_legajos
from pampa.modelos import PedidoGuiado
from tests.fabrica import DATOS, PROHIBIDO, RAIZ

_EJEMPLO = RAIZ / "docs" / "agente" / "ejemplo-denuncia.json"


def test_revisar_todas(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["revisar", "--todas"]) == 0
    salida = capsys.readouterr().out
    assert "Denuncias revisadas: 40" in salida
    assert "Completas: 14" in salida
    assert "Incompletas: 26" in salida
    assert "El estado no es un veredicto de cobertura." in salida
    for palabra in PROHIBIDO:
        assert palabra not in salida.lower()


def test_revisar_documento_vacio(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["revisar", "DEN-DOC0Q"]) == 0
    salida = capsys.readouterr().out
    assert "Estado: incompleta" in salida
    assert "Fotos de los daños" in salida


def test_revisar_fechas_invertidas(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["revisar", "DEN-FEC2K"]) == 0
    salida = capsys.readouterr().out
    assert "Estado: completa" in salida
    assert "posterior a la fecha de la denuncia" in salida


def test_denuncia_ausente(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["revisar", "DEN-ZZZZZ"]) == 2
    assert "No existe la denuncia DEN-ZZZZZ." in capsys.readouterr().out


def test_falta_el_objetivo(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["revisar"]) == 2
    assert "Indica un id de denuncia o --todas." in capsys.readouterr().out


def test_legajo_compara_el_ejemplo(
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("pampa.guiar.hoy_del_caso", lambda momento=None: date(2026, 11, 22))
    assert ejecutar(["legajo", str(_EJEMPLO), "--comparar"]) == 0
    salida = capsys.readouterr().out
    assert "Estado: lista_para_revision" in salida
    assert "numero_de_poliza: POL-YLBC5" in salida
    assert "POL_ID: POL-YLBC5" in salida
    assert "QQ025ZZ" in salida
    assert "2026-11-21" in salida
    assert "- Ninguna" in salida
    assert "denuncia_tardia" not in salida
    assert "registro_conductor (pendiente de carga)" in salida
    assert "Deriva la denuncia a un liquidador." in salida
    assert len(set(re.findall(r"DEN-[A-Z0-9]{5}", salida))) == 1
    for palabra in PROHIBIDO:
        assert palabra not in salida.lower()


def test_legajo_muestra_senales_fuera_del_crm(capsys: pytest.CaptureFixture[str]) -> None:
    ruta = RAIZ / "docs" / "agente" / "ejemplo-senales.json"
    assert ejecutar(["legajo", str(ruta), "--comparar"]) == 0
    salida = capsys.readouterr().out
    assert "Estado: lista_para_revision" in salida
    assert "POL_ID: POL-N3W15" in salida
    assert "robo_total_poliza_nueva" in salida
    assert "siniestro_cerca_del_inicio" in salida
    assert "Señales para revisión" in salida
    assert "fraude" not in salida.lower()


def test_legajo_sin_comparar(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["legajo", str(_EJEMPLO)]) == 2
    assert "Agrega --comparar" in capsys.readouterr().out


def test_legajo_json_ileible(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ruta = tmp_path / "roto.json"
    ruta.write_text("{", encoding="utf-8")
    assert ejecutar(["legajo", str(ruta), "--comparar"]) == 1
    assert "No se pudo leer el archivo como JSON." in capsys.readouterr().out


def test_legajo_incompleto_no_inventa_columnas(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    ruta = tmp_path / "incompleta.json"
    ruta.write_text(
        """
        {
          "poliza_o_patente": "POL-4G5JJ",
          "tipo_siniestro": "granizo",
          "fecha_siniestro": "2026-04-03",
          "relato": "desconocido",
          "tercero": "ninguno",
          "documentos_declarados": "ninguno",
          "formato_legajo": "generico"
        }
        """,
        encoding="utf-8",
    )
    assert ejecutar(["legajo", str(ruta), "--comparar"]) == 0
    salida = capsys.readouterr().out
    assert "Estado: incompleta" in salida
    assert "Todavía no hay legajo para comparar." in salida
    assert "POL_ID" not in salida


def test_comparacion_al_lado_o_abajo() -> None:
    pedido = PedidoGuiado.model_validate_json(_EJEMPLO.read_text(encoding="utf-8"))
    generico, crm = comparar_legajos(DATOS, pedido)
    assert generico.legajo is not None and crm.legajo is not None
    assert generico.legajo["identificador_de_la_denuncia"] == crm.legajo["CLM_ID"]
    ancho = formatear_comparacion(generico, crm, columnas=200)
    primera = ancho.splitlines()[1]
    assert "Genérico. Lo lee quien denuncia." in primera
    assert "CRM. Lo carga Paula." in primera
    angosto = formatear_comparacion(generico, crm, columnas=40)
    assert angosto.splitlines()[1] == "Genérico. Lo lee quien denuncia."
    assert any(linea == "CRM. Lo carga Paula." for linea in angosto.splitlines())
    assert not any(
        "Genérico. Lo lee quien denuncia." in linea and "CRM. Lo carga Paula." in linea
        for linea in angosto.splitlines()
    )
