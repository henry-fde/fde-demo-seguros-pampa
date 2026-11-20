"""Contrato de la CLI."""

import pytest

from pampa.cli import ejecutar
from tests.fabrica import PROHIBIDO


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
