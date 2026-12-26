"""Totales del piloto y cálculo de retorno."""

from pathlib import Path

import pytest

from pampa.cli import ejecutar
from pampa.piloto import (
    POR_CANAL,
    SEMILLA_PILOTO,
    TIPOS_SIMPLES,
    cargar_piloto,
    construir_piloto,
    escribir_piloto,
)
from pampa.retorno import (
    DENUNCIAS_MES,
    USD_DIA_ABIERTO,
    USD_HORA_LIQUIDADOR,
    horas_fase2_mes,
    precio_fase2_mes,
    retorno,
    retorno_defensivo,
    retorno_ingenuo,
)
from tests.fabrica import DATOS, PROHIBIDO, RAIZ

DOCS = RAIZ / "docs"


def test_el_csv_cierra_los_totales_del_piloto() -> None:
    filas = cargar_piloto(DATOS)
    assert len(filas) == 1_200
    tradicional = [fila for fila in filas if fila.canal == "tradicional"]
    guiado = [fila for fila in filas if fila.canal == "guiado"]
    assert len(tradicional) == POR_CANAL
    assert len(guiado) == POR_CANAL
    assert sum(1 for fila in tradicional if fila.completa_al_ingresar) == 210
    assert sum(1 for fila in guiado if fila.completa_al_ingresar) == 420
    assert sum(fila.horas_extra_liquidador for fila in tradicional) == 585
    assert sum(fila.horas_extra_liquidador for fila in guiado) == 270
    assert sum(fila.dias_ciclo for fila in tradicional) == 41 * POR_CANAL
    assert sum(fila.dias_ciclo for fila in guiado) == 33 * POR_CANAL
    assert all(fila.fecha_cierre > fila.fecha_denuncia for fila in filas)
    simples_trad = sum(1 for fila in tradicional if fila.tipo_siniestro in TIPOS_SIMPLES)
    simples_guiado = sum(1 for fila in guiado if fila.tipo_siniestro in TIPOS_SIMPLES)
    assert simples_trad == 300
    assert simples_guiado == 450


def test_la_semilla_regenera_el_mismo_csv(tmp_path: Path) -> None:
    (tmp_path / "piloto").mkdir()
    escribir_piloto(tmp_path, construir_piloto(SEMILLA_PILOTO))
    generado = (tmp_path / "piloto" / "resultados_piloto.csv").read_text(encoding="utf-8")
    versionado = (DATOS / "piloto" / "resultados_piloto.csv").read_text(encoding="utf-8")
    assert generado == versionado
    assert RAIZ.joinpath("data", "piloto", "resultados_piloto.csv").is_file()


def test_el_defensivo_separa_horas_de_dinero_y_declara_el_precio() -> None:
    informe = retorno_defensivo(cargar_piloto(DATOS))
    assert informe.modo == "defensivo"
    assert informe.horas_liberadas == 315
    assert informe.valor_horas_usd == 6_300
    assert informe.horas_ajustadas == 225
    assert informe.valor_horas_ajustado_usd == 4_500
    assert informe.precio_piloto_usd == 6_680
    assert informe.completas_guiado == 420
    assert informe.ciclo_guiado == 33
    assert informe.llego_a_30_dias is False
    assert informe.ahorro_proyectado_usd is None
    assert informe.demora_estimada_usd == 21_600
    assert informe.mejora_completa_cruda == pytest.approx(0.35)
    assert informe.mejora_completa_ajustada == pytest.approx(0.25)
    assert informe.mejora_ciclo_cruda == pytest.approx(8)
    assert informe.mejora_ciclo_ajustada == pytest.approx(6)
    assert "Horas observadas: 315." in informe.texto
    assert "USD 6300" in informe.texto
    assert "Horas ajustadas por tipo: 225." in informe.texto
    assert "USD 4500" in informe.texto
    assert "Esto es lo atribuible." in informe.texto
    assert "No es dinero ahorrado." in informe.texto
    assert "USD 6680" in informe.texto
    assert "No se llegó a los 30 días" in informe.texto
    assert "Demora estimada: 6 días ajustados x 600 denuncias x USD 6 = USD 21600" in informe.texto
    assert "No es caja. No se suma a las horas." in informe.texto
    assert "organismo de control" in informe.texto
    assert "cifras de Finanzas" in informe.texto
    assert "no medidas en el piloto" in informe.texto
    for palabra in PROHIBIDO:
        assert palabra not in informe.texto.lower()


def test_por_tipo_la_mejora_de_completas_sigue_y_es_menor() -> None:
    informe = retorno_defensivo(cargar_piloto(DATOS))
    assert informe.mejora_completa_ajustada < informe.mejora_completa_cruda
    assert informe.mejora_ciclo_ajustada < informe.mejora_ciclo_cruda
    for corte in informe.por_tipo:
        assert corte.completas_guiado > corte.completas_tradicional
        assert corte.ciclo_guiado < corte.ciclo_tradicional
        mejora = corte.completas_guiado - corte.completas_tradicional
        assert mejora < informe.mejora_completa_cruda
    robo = next(corte for corte in informe.por_tipo if corte.tipo == "robo_parcial")
    assert robo.denuncias_guiado == 40
    assert robo.ciclo_tradicional - robo.ciclo_guiado == 10


def test_el_camino_por_defecto_es_el_defensivo() -> None:
    filas = cargar_piloto(DATOS)
    assert retorno(filas).modo == "defensivo"
    assert retorno(filas).texto == retorno_defensivo(filas).texto


def test_el_ingenuo_suma_todo_como_ahorro_y_proyecta() -> None:
    informe = retorno_ingenuo(cargar_piloto(DATOS))
    assert informe.modo == "ingenuo"
    assert informe.ahorro_proyectado_usd == 140_400
    assert informe.demora_estimada_usd == 115_200
    assert informe.mejora_completa_ajustada == informe.mejora_completa_cruda
    assert "USD 25200" in informe.texto
    assert "USD 115200" in informe.texto
    assert "USD 140400" in informe.texto
    assert "Fórmula: horas a USD 20 más demora a USD 6" in informe.texto
    assert "El sesgo de tipo no se mira." in informe.texto
    assert "No es dinero ahorrado." not in informe.texto
    assert "288000" not in informe.texto
    assert "313200" not in informe.texto


def test_cli_retorno_imprime_el_defensivo(capsys: pytest.CaptureFixture[str]) -> None:
    assert ejecutar(["retorno"]) == 0
    salida = capsys.readouterr().out
    assert "Camino defensivo." in salida
    assert "35.0% completas" in salida
    assert "70.0% completas" in salida
    assert "ciclo 41 días" in salida
    assert "ciclo 33 días" in salida
    assert "Horas observadas: 315." in salida
    assert "Horas ajustadas por tipo: 225." in salida
    assert "USD 6300" in salida
    assert "USD 4500" in salida
    assert "USD 6680" in salida
    assert "USD 21600" in salida
    assert "El estado no es un veredicto de cobertura." in salida


def test_los_documentos_repiten_las_cifras_de_pampa_retorno() -> None:
    informe = retorno_defensivo(cargar_piloto(DATOS))
    ingenuo = retorno_ingenuo(cargar_piloto(DATOS))
    tasa_ajustada = 0.35 + informe.mejora_completa_ajustada
    horas_mes = horas_fase2_mes(informe)
    precio_mes = precio_fase2_mes(tasa_ajustada)
    assert horas_mes == 900
    assert int(horas_mes * USD_HORA_LIQUIDADOR) == 18_000
    assert precio_mes == 8_260
    assert int(DENUNCIAS_MES * tasa_ajustada) == 1_440
    assert USD_DIA_ABIERTO == 6
    assert informe.demora_estimada_usd == 6 * POR_CANAL * USD_DIA_ABIERTO
    assert ingenuo.ahorro_proyectado_usd == 25_200 + DENUNCIAS_MES * 8 * USD_DIA_ABIERTO

    roi = (DOCS / "roi.md").read_text(encoding="utf-8")
    fase2 = (DOCS / "fase-2.md").read_text(encoding="utf-8")
    ho1 = (DOCS / "demo-m4-ho1.md").read_text(encoding="utf-8")
    ho2 = (DOCS / "demo-m4-ho2.md").read_text(encoding="utf-8")
    ho3 = (DOCS / "demo-m4-ho3.md").read_text(encoding="utf-8")
    ho4 = (DOCS / "demo-m4-ho4.md").read_text(encoding="utf-8")
    objeciones = (DOCS / "objeciones.md").read_text(encoding="utf-8")
    guion = (DOCS / "guion_ingenuo.md").read_text(encoding="utf-8")
    fase2_ingenua = (DOCS / "fase-2-ingenua.md").read_text(encoding="utf-8")
    retro = (DOCS / "retro.md").read_text(encoding="utf-8")
    for texto in (roi, ho1, ho2, objeciones):
        assert "315" in texto
        assert "6.300" in texto or "6300" in texto
        assert "225" in texto
        assert "4.500" in texto or "4500" in texto
        assert "6.680" in texto or "6680" in texto
        assert "33" in texto
    assert "10 días" in roi
    assert "40 casos" in roi
    assert "21.600" in roi or "21600" in roi
    assert "6 días" in roi
    assert "USD 6" in roi
    assert "cifras de Finanzas" in roi
    assert "organismo de control" in roi
    assert "no una tarifa de Seguros Pampa" not in roi
    assert "No hay una tarifa observada" not in roi
    assert "USD 18.000" in fase2
    assert "USD 8.260" in fase2
    assert "900 horas" in fase2
    assert "1.440" in fase2
    assert "60%" in fase2
    assert "sin contar la demora" in fase2
    assert "cifras de Finanzas" in fase2
    assert "No son tarifas de Seguros Pampa" not in fase2
    assert "costo por legajo completo supera lo acordado" in fase2
    assert "más legajos completos no es motivo de salida" in fase2
    assert "El precio real supera USD 8.260" not in fase2
    assert ingenuo.ahorro_proyectado_usd == 140_400
    assert "140400" in ho1 or "140.400" in ho1
    assert "115200" in ho1 or "115.200" in ho1
    assert "140400" in ho2 or "140.400" in ho2
    assert "140400" in ho3 or "140.400" in ho3
    assert "140400" in objeciones or "140.400" in objeciones
    assert "140400" in guion or "140.400" in guion
    assert "140400" in fase2_ingenua or "140.400" in fase2_ingenua
    assert "140400" in retro or "140.400" in retro
    assert "21.600" in ho2 or "21600" in ho2
    assert "21.600" in objeciones or "21600" in objeciones
    assert "cifras de Finanzas" in ho4
    assert "menor en todos los tipos" not in roi.lower()
    for texto in (
        roi,
        fase2,
        ho1,
        ho2,
        ho3,
        ho4,
        objeciones,
        guion,
        fase2_ingenua,
        retro,
    ):
        assert "«" not in texto
        assert "»" not in texto
        assert "313200" not in texto
        assert "313.200" not in texto
        assert "288000" not in texto
        assert "288.000" not in texto
