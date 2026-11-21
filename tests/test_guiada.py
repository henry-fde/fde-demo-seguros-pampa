"""Tool guiada: secreto, legajo y rutas de producción."""

from collections.abc import Iterator
from typing import cast

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from pampa.api import crear_app
from pampa.catalogo import cargar_campos_crm
from pampa.config import Ajustes
from tests.fabrica import DATOS, PROHIBIDO

HEADER = "X-Pampa-Tool"
SECRETO = "secreto-de-prueba"
_GRANIZO = ("registro_conductor", "cedula_vehiculo", "fotos_danos")


def _ajustes(entorno: str = "local", limite: int = 60) -> Ajustes:
    return Ajustes(
        entorno=entorno,
        nivel_log="ERROR",
        dir_datos=str(DATOS),
        limite_por_minuto=limite,
        tool_secret_header=HEADER,
        tool_secret=SECRETO,
    )


@pytest.fixture
def cliente_tool() -> Iterator[TestClient]:
    with TestClient(crear_app(_ajustes())) as cliente:
        yield cliente


def _docs(codigos: tuple[str, ...]) -> list[dict[str, str]]:
    return [{"tipo": codigo} for codigo in codigos]


def _pedido(**cambios: object) -> dict[str, object]:
    base: dict[str, object] = {
        "numero_poliza": "POL-4G5JJ",
        "tipo_siniestro": "granizo",
        "fecha_siniestro": "2026-04-03",
        "relato": "Cayó granizo sobre el capó del auto de muestra.",
        "documentos_declarados": _docs(_GRANIZO),
    }
    base.update(cambios)
    return base


def _post(
    cliente: TestClient,
    cuerpo: dict[str, object],
    secreto: str | None = SECRETO,
) -> Response:
    headers = {HEADER: secreto} if secreto is not None else {}
    return cast(Response, cliente.post("/api/v1/denuncias/guiada", json=cuerpo, headers=headers))


def test_el_secreto_se_lee_sin_prefijo(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TOOL_SECRET_HEADER", HEADER)
    monkeypatch.setenv("TOOL_SECRET", SECRETO)
    ajustes = Ajustes(nivel_log="ERROR", dir_datos=str(DATOS))
    assert ajustes.tool_secret_header == HEADER
    assert ajustes.tool_secret == SECRETO


def test_sin_secreto_es_401(cliente_tool: TestClient) -> None:
    respuesta = cliente_tool.post("/api/v1/denuncias/guiada", json=_pedido())
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "No autorizado.", "status_code": 401}


def test_secreto_incorrecto_es_401(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido(), secreto="otra-cosa")
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "No autorizado.", "status_code": 401}


def test_secreto_vacio_en_el_entorno_no_autoriza() -> None:
    ajustes = Ajustes(
        nivel_log="ERROR",
        dir_datos=str(DATOS),
        tool_secret_header=HEADER,
        tool_secret="",
    )
    with TestClient(crear_app(ajustes)) as cliente:
        respuesta = cliente.post(
            "/api/v1/denuncias/guiada",
            json=_pedido(),
            headers={HEADER: ""},
        )
    assert respuesta.status_code == 401
    assert respuesta.json()["detail"] == "No autorizado."


def test_con_secreto_lista_para_revision(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido())
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert cuerpo["faltantes"] == []
    assert "liquidador" in cuerpo["siguiente_paso"]
    legajo = cuerpo["legajo"]
    assert legajo["numero_de_poliza"] == "POL-4G5JJ"
    assert legajo["patente_del_vehiculo"] == "QQ002ZZ"
    assert legajo["estado_del_legajo"] == "completa"
    assert all(doc["carga"] == "pendiente_de_carga" for doc in legajo["documentos"])
    _sin_veredicto(respuesta.text)


def test_formato_crm_usa_los_nombres_internos(cliente_tool: TestClient) -> None:
    campos = cargar_campos_crm(DATOS / "campos_crm.yaml")
    nombres = [campo.nombre_interno for campo in campos.campos]
    respuesta = _post(cliente_tool, _pedido(formato_legajo="crm"))
    assert respuesta.status_code == 200
    legajo = respuesta.json()["legajo"]
    assert list(legajo.keys()) == nombres
    assert legajo["POL_ID"] == "POL-4G5JJ"
    assert legajo["EST_LEG"] == "completa"
    assert legajo["DOC_ADJ"][0]["carga"] == "pendiente_de_carga"
    _sin_veredicto(respuesta.text)


def test_incompleta_trae_pregunta_y_no_trae_legajo(cliente_tool: TestClient) -> None:
    respuesta = _post(
        cliente_tool,
        _pedido(tipo_siniestro="choque_con_tercero", documentos_declarados=[], relato=""),
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "incompleta"
    assert cuerpo["legajo"] is None
    codigos = {item["codigo"] for item in cuerpo["faltantes"]}
    assert "relato" in codigos
    assert "nombre_tercero" in codigos
    assert all(item["pregunta"] for item in cuerpo["faltantes"])
    _sin_veredicto(respuesta.text)


def test_poliza_vencida_queda_lista_con_alerta(cliente_tool: TestClient) -> None:
    respuesta = _post(
        cliente_tool,
        _pedido(numero_poliza="POL-V3NCQ", fecha_siniestro="2026-06-01"),
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert any(item["codigo"] == "poliza_fuera_de_vigencia" for item in cuerpo["alertas"])


def test_patente_encuentra_la_poliza(cliente_tool: TestClient) -> None:
    pedido = _pedido()
    del pedido["numero_poliza"]
    pedido["patente"] = "qq 002 zz"
    respuesta = _post(cliente_tool, pedido)
    assert respuesta.status_code == 200
    assert respuesta.json()["legajo"]["numero_de_poliza"] == "POL-4G5JJ"


def test_sin_poliza_ni_patente_es_422(cliente_tool: TestClient) -> None:
    pedido = _pedido()
    del pedido["numero_poliza"]
    respuesta = _post(cliente_tool, pedido)
    assert respuesta.status_code == 422
    assert respuesta.json() == {
        "detail": "El cuerpo no cumple el esquema de la denuncia guiada.",
        "status_code": 422,
    }


def test_produccion_no_expone_ho1() -> None:
    aplicacion = crear_app(_ajustes(entorno="produccion"))
    rutas = {getattr(ruta, "path", "") for ruta in aplicacion.routes}
    assert "/api/v1/denuncias/revisar" not in rutas
    assert "/api/v1/denuncias/guiada" in rutas
    assert "/api/v1/salud" in rutas
    with TestClient(aplicacion) as cliente:
        revisar = cliente.post(
            "/api/v1/denuncias/revisar",
            json={"id_denuncia": "DEN-DOC0Q"},
        )
        salud = cliente.get("/api/v1/salud")
        esquema = cliente.get("/openapi.json")
        guiada = _post(cliente, _pedido())
    assert revisar.status_code == 404
    assert revisar.json()["status_code"] == 404
    assert salud.status_code == 200
    assert salud.json() == {"estado": "ok"}
    assert esquema.status_code == 404
    assert guiada.status_code == 200
    assert "access-control-allow-origin" not in guiada.headers
    _sin_veredicto(guiada.text)


def test_salud_no_gasta_el_limite() -> None:
    with TestClient(crear_app(_ajustes(limite=1))) as cliente:
        assert cliente.get("/api/v1/salud").status_code == 200
        assert cliente.get("/api/v1/salud").status_code == 200
        respuesta = _post(cliente, _pedido())
    assert respuesta.status_code == 200


def test_el_endpoint_de_ho1_sigue_sin_secreto(cliente: TestClient) -> None:
    respuesta = cliente.post(
        "/api/v1/denuncias/revisar",
        json={"id_denuncia": "DEN-DOC0Q"},
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "incompleta"


def _sin_veredicto(texto: str) -> None:
    minusculas = texto.lower()
    for palabra in PROHIBIDO:
        assert palabra not in minusculas
