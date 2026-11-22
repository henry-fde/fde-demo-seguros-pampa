"""El lote de muestra queda 14 a 26 y nadie emite un veredicto."""

import logging

import pytest
from pydantic import ValidationError

from pampa.almacen import cargar_almacen
from pampa.catalogo import cargar_campos_crm, cargar_catalogo
from pampa.generar import SEMILLA, construir_lote
from pampa.modelos import ResultadoRevision
from pampa.revisar import revisar_denuncia
from tests.fabrica import DATOS, PROHIBIDO, denuncia_completa, poliza_vigente, sin_veredicto


def test_hay_14_completas_y_26_incompletas() -> None:
    catalogo = cargar_catalogo(DATOS / "documentos_por_tipo.yaml")
    almacen = cargar_almacen(DATOS)
    assert len(almacen.denuncias) == 40
    assert len(almacen.polizas) == 31
    assert "POL-N3W15" in almacen.polizas
    resultados = [
        revisar_denuncia(
            denuncia,
            almacen.polizas.get(denuncia.poliza_id),
            catalogo,
            registrar=False,
        )
        for denuncia in almacen.listar_denuncias()
    ]
    completas = sum(1 for resultado in resultados if resultado.estado == "completa")
    assert completas == 14
    assert len(resultados) - completas == 26
    for resultado in resultados:
        sin_veredicto(resultado)


@pytest.mark.parametrize("estado", ["aprobada", "cubierta"])
def test_el_modelo_rechaza_un_veredicto(estado: str) -> None:
    with pytest.raises(ValidationError):
        ResultadoRevision.model_validate(
            {
                "id_denuncia": "DEN-DOC0Q",
                "estado": estado,
                "faltantes": [],
                "alertas": [],
            }
        )


def test_la_respuesta_no_acepta_un_campo_extra() -> None:
    with pytest.raises(ValidationError):
        ResultadoRevision.model_validate(
            {
                "id_denuncia": "DEN-DOC0Q",
                "estado": "completa",
                "faltantes": [],
                "alertas": [],
                "veredicto": "listo",
            }
        )


def test_los_archivos_versionados_salen_de_la_semilla() -> None:
    catalogo = cargar_catalogo(DATOS / "documentos_por_tipo.yaml")
    polizas, denuncias = construir_lote(catalogo, SEMILLA)
    repetido = construir_lote(catalogo, SEMILLA)
    assert [item.model_dump() for item in polizas] == [item.model_dump() for item in repetido[0]]
    assert [item.model_dump() for item in denuncias] == [item.model_dump() for item in repetido[1]]
    almacen = cargar_almacen(DATOS)
    en_disco_polizas = [item.model_dump() for item in almacen.listar_polizas()]
    en_disco_denuncias = [item.model_dump() for item in almacen.listar_denuncias()]
    assert en_disco_polizas == [item.model_dump() for item in polizas]
    assert en_disco_denuncias == [item.model_dump() for item in denuncias]


def test_campos_crm_se_leen_y_no_piden_veredicto() -> None:
    campos = cargar_campos_crm(DATOS / "campos_crm.yaml")
    nombres = {campo.nombre_interno for campo in campos.campos}
    assert {"CLM_ID", "EST_LEG"} <= nombres
    texto = " ".join(campo.descripcion for campo in campos.campos).lower()
    for palabra in PROHIBIDO:
        assert palabra not in texto


def test_el_log_no_incluye_el_relato(caplog: pytest.LogCaptureFixture) -> None:
    catalogo = cargar_catalogo(DATOS / "documentos_por_tipo.yaml")
    relato = "Relato secreto de la muestra que no debe registrarse."
    denuncia = denuncia_completa(catalogo, relato=relato)
    logger = logging.getLogger("pampa")
    propagaba = logger.propagate
    logger.setLevel(logging.INFO)
    logger.propagate = True
    try:
        with caplog.at_level(logging.INFO, logger="pampa.revisar"):
            revisar_denuncia(denuncia, poliza_vigente(), catalogo)
    finally:
        logger.propagate = propagaba
    assert relato not in caplog.text
    for record in caplog.records:
        contexto = getattr(record, "contexto", {})
        assert relato not in str(contexto)
    assert "denuncia_revisada" in caplog.text
