"""Contrato HTTP del slice local."""

from pathlib import Path

from fastapi.testclient import TestClient
from pytest import MonkeyPatch

from pampa.almacen import cargar_almacen
from pampa.api import crear_app
from pampa.config import Ajustes
from pampa.generar import ID_DOCUMENTO_VACIO, ID_FECHAS_INVERTIDAS
from tests.fabrica import DATOS, PROHIBIDO


def test_una_linea_vacia_en_env_usa_el_default(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    ruta = tmp_path / ".env"
    ruta.write_text(
        "PAMPA_ENTORNO=\nPAMPA_NIVEL_LOG=\nPAMPA_LIMITE_POR_MINUTO=\nPAMPA_ORIGENES_CORS=\n",
        encoding="utf-8",
    )
    for nombre in (
        "PAMPA_ENTORNO",
        "PAMPA_NIVEL_LOG",
        "PAMPA_LIMITE_POR_MINUTO",
        "PAMPA_ORIGENES_CORS",
    ):
        monkeypatch.delenv(nombre, raising=False)
    cfg = Ajustes(_env_file=ruta)
    assert cfg.entorno == "local"
    assert cfg.nivel_log == "INFO"
    assert cfg.limite_por_minuto == 60
    assert cfg.origenes() == ["http://127.0.0.1:8000", "http://localhost:8000"]


def test_revisar_por_id(cliente: TestClient) -> None:
    respuesta = cliente.post(
        "/api/v1/denuncias/revisar",
        json={"id_denuncia": ID_DOCUMENTO_VACIO},
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "incompleta"
    assert any(item["codigo"] == "fotos_danos" for item in cuerpo["faltantes"])
    assert respuesta.headers["x-content-type-options"] == "nosniff"
    assert respuesta.headers["x-frame-options"] == "DENY"
    texto = respuesta.text.lower()
    for palabra in PROHIBIDO:
        assert palabra not in texto


def test_fechas_invertidas_siguen_completas(cliente: TestClient) -> None:
    respuesta = cliente.post(
        "/api/v1/denuncias/revisar",
        json={"id_denuncia": ID_FECHAS_INVERTIDAS},
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "completa"
    assert any(item["codigo"] == "fechas_invertidas" for item in cuerpo["alertas"])


def test_denuncia_en_el_cuerpo(cliente: TestClient) -> None:
    denuncia = cargar_almacen(DATOS).denuncias[ID_DOCUMENTO_VACIO].model_dump()
    respuesta = cliente.post("/api/v1/denuncias/revisar", json={"denuncia": denuncia})
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "incompleta"


def test_denuncia_desconocida(cliente: TestClient) -> None:
    respuesta = cliente.post("/api/v1/denuncias/revisar", json={"id_denuncia": "DEN-ZZZZZ"})
    assert respuesta.status_code == 404
    assert respuesta.json() == {
        "detail": "No existe la denuncia DEN-ZZZZZ.",
        "status_code": 404,
    }


def test_cuerpo_invalido(cliente: TestClient) -> None:
    respuesta = cliente.post("/api/v1/denuncias/revisar", json={})
    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "El cuerpo no cumple el esquema de revisión.",
        "status_code": 422,
    }


def test_no_se_aceptan_las_dos_fuentes(cliente: TestClient) -> None:
    denuncia = cargar_almacen(DATOS).denuncias[ID_DOCUMENTO_VACIO].model_dump()
    respuesta = cliente.post(
        "/api/v1/denuncias/revisar",
        json={"id_denuncia": ID_DOCUMENTO_VACIO, "denuncia": denuncia},
    )
    assert respuesta.status_code == 422
    assert set(respuesta.json()) == {"detail", "status_code"}


def test_limite_de_tasa() -> None:
    aplicacion = crear_app(Ajustes(nivel_log="ERROR", dir_datos=str(DATOS), limite_por_minuto=1))
    with TestClient(aplicacion) as cliente:
        primero = cliente.post(
            "/api/v1/denuncias/revisar",
            json={"id_denuncia": ID_DOCUMENTO_VACIO},
        )
        segundo = cliente.post(
            "/api/v1/denuncias/revisar",
            json={"id_denuncia": ID_DOCUMENTO_VACIO},
        )
    assert primero.status_code == 200
    assert segundo.status_code == 429
    assert segundo.json()["status_code"] == 429


def test_openapi_no_promete_un_veredicto(cliente: TestClient) -> None:
    respuesta = cliente.get("/openapi.json")
    assert respuesta.status_code == 200
    texto = respuesta.text.lower()
    for palabra in PROHIBIDO:
        assert palabra not in texto
