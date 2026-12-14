"""Tool guiada: secreto, legajo y rutas de producción."""

from collections.abc import Iterator
from datetime import UTC, date, datetime
from typing import cast

import pytest
from fastapi.testclient import TestClient
from httpx import Response

from pampa.api import crear_app
from pampa.catalogo import cargar_campos_crm
from pampa.config import Ajustes
from pampa.guiar import hoy_del_caso
from tests.fabrica import DATOS, PROHIBIDO

HEADER = "x-faro-tool-secret"
SECRETO = "secreto-de-prueba"
_DOCS_GRANIZO = "registro_conductor, cedula_vehiculo, fotos_danos"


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


def _pedido(**cambios: object) -> dict[str, object]:
    base: dict[str, object] = {
        "poliza_o_patente": "POL-4G5JJ",
        "tipo_siniestro": "granizo",
        "fecha_siniestro": "2026-04-03",
        "relato": "Cayó granizo sobre el capó del auto de muestra.",
        "tercero": "ninguno",
        "documentos_declarados": _DOCS_GRANIZO,
        "formato_legajo": "generico",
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


def test_el_encabezado_por_defecto_es_el_de_faro() -> None:
    assert Ajustes.model_fields["tool_secret_header"].default == "x-faro-tool-secret"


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


def test_bearer_no_cuenta_como_secreto(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido(), secreto=f"Bearer {SECRETO}")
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
    assert legajo["patente_del_vehiculo"] == "****2ZZ"
    assert "QQ002ZZ" not in respuesta.text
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
        _pedido(
            tipo_siniestro="choque_con_tercero",
            documentos_declarados="ninguno",
            relato="desconocido",
            tercero="ninguno",
        ),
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
        _pedido(poliza_o_patente="POL-V3NCQ", fecha_siniestro="2026-06-01"),
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert any(item["codigo"] == "poliza_fuera_de_vigencia" for item in cuerpo["alertas"])


def test_patente_encuentra_la_poliza(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido(poliza_o_patente="qq 002 zz"))
    assert respuesta.status_code == 200
    assert respuesta.json()["legajo"]["numero_de_poliza"] == "POL-4G5JJ"


@pytest.mark.parametrize(
    "texto",
    ["3 de abril de 2026", "03/04/2026", "3-4-2026", "2026-04-03"],
)
def test_cada_formato_de_fecha_queda_en_el_legajo(cliente_tool: TestClient, texto: str) -> None:
    respuesta = _post(cliente_tool, _pedido(fecha_siniestro=texto))
    assert respuesta.status_code == 200
    assert respuesta.json()["legajo"]["fecha_del_siniestro"] == "2026-04-03"
    _sin_veredicto(respuesta.text)


def test_sin_anio_pregunta_solo_el_anio(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido(fecha_siniestro="3 de abril"))
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "incompleta"
    assert cuerpo["legajo"] is None
    anios = [item for item in cuerpo["faltantes"] if item["codigo"] == "anio_siniestro"]
    assert len(anios) == 1
    assert anios[0]["pregunta"] == "¿De qué año fue?"
    assert not any(item["codigo"] == "fecha_siniestro" for item in cuerpo["faltantes"])
    assert "2026" not in respuesta.text
    _sin_veredicto(respuesta.text)


def test_fecha_ambigua_o_invalida_pregunta_de_nuevo(cliente_tool: TestClient) -> None:
    ambigua = _post(cliente_tool, _pedido(fecha_siniestro="3/4/26"))
    invalida = _post(cliente_tool, _pedido(fecha_siniestro="32 de abril de 2026"))
    assert ambigua.status_code == 200
    assert invalida.status_code == 200
    assert "más de una forma" in ambigua.json()["faltantes"][0]["pregunta"]
    assert "no se entiende" in invalida.json()["faltantes"][0]["pregunta"]
    assert ambigua.json()["legajo"] is None
    assert invalida.json()["legajo"] is None
    _sin_veredicto(ambigua.text)
    _sin_veredicto(invalida.text)


def test_ayer_usa_el_dia_anterior_de_argentina(
    cliente_tool: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("pampa.guiar.hoy_del_caso", lambda momento=None: date(2026, 11, 22))
    respuesta = _post(
        cliente_tool,
        _pedido(poliza_o_patente="POL-YLBC5", fecha_siniestro="ayer"),
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert cuerpo["legajo"]["fecha_del_siniestro"] == "2026-11-21"
    assert cuerpo["legajo"]["fecha_de_la_denuncia"] == "2026-11-22"
    assert cuerpo["senales_para_revision"] == []
    assert "senales_para_revision" not in cuerpo["legajo"]
    _sin_veredicto(respuesta.text)


def test_la_tool_devuelve_las_senales_fuera_del_legajo(
    cliente_tool: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("pampa.guiar.hoy_del_caso", lambda momento=None: date(2026, 12, 11))
    respuesta = _post(
        cliente_tool,
        _pedido(
            poliza_o_patente="POL-N3W15",
            tipo_siniestro="robo_total",
            fecha_siniestro="2026-04-03",
            relato="Le robaron el auto completo dos días después de contratar.",
            documentos_declarados="registro_conductor, cedula_vehiculo, denuncia_policial",
            formato_legajo="crm",
        ),
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert "senales_para_revision" in cuerpo
    assert "senales_para_revision" not in cuerpo["legajo"]
    assert [item["codigo"] for item in cuerpo["senales_para_revision"]] == [
        "denuncia_tardia",
        "siniestro_cerca_del_inicio",
        "robo_total_poliza_nueva",
    ]
    assert cuerpo["legajo"]["POL_ID"] == "POL-N3W15"
    _sin_veredicto(respuesta.text)


def test_de_noche_utc_la_denuncia_sigue_en_el_dia_de_argentina() -> None:
    noche = datetime(2026, 11, 22, 1, 30, tzinfo=UTC)
    assert hoy_del_caso(noche) == date(2026, 11, 21)


def test_fecha_posterior_sigue_siendo_alerta(
    cliente_tool: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("pampa.guiar.hoy_del_caso", lambda momento=None: date(2026, 4, 1))
    respuesta = _post(cliente_tool, _pedido(fecha_siniestro="3 de abril de 2026"))
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert any(item["codigo"] == "fechas_invertidas" for item in cuerpo["alertas"])
    assert cuerpo["legajo"]["fecha_del_siniestro"] == "2026-04-03"
    assert cuerpo["legajo"]["fecha_de_la_denuncia"] == "2026-04-01"
    _sin_veredicto(respuesta.text)


def test_desconocido_y_ninguno_van_a_faltantes(cliente_tool: TestClient) -> None:
    respuesta = _post(
        cliente_tool,
        _pedido(
            poliza_o_patente="ninguno",
            tipo_siniestro="no sabe",
            fecha_siniestro="desconocido",
            relato="no sé",
            tercero="ninguno",
            documentos_declarados="ninguno",
        ),
    )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "incompleta"
    assert cuerpo["legajo"] is None
    codigos = {item["codigo"] for item in cuerpo["faltantes"]}
    assert {"poliza", "tipo", "fecha_siniestro", "relato"} <= codigos
    assert all(item["pregunta"] for item in cuerpo["faltantes"])
    _sin_veredicto(respuesta.text)


def test_documentos_separados_por_coma(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido())
    assert respuesta.status_code == 200
    documentos = respuesta.json()["legajo"]["documentos"]
    assert [doc["tipo"] for doc in documentos] == [
        "registro_conductor",
        "cedula_vehiculo",
        "fotos_danos",
    ]


def test_formato_invalido_queda_generico_con_alerta(cliente_tool: TestClient) -> None:
    respuesta = _post(cliente_tool, _pedido(formato_legajo="excel"))
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert "numero_de_poliza" in cuerpo["legajo"]
    assert "POL_ID" not in cuerpo["legajo"]
    assert any(item["codigo"] == "formato_legajo" for item in cuerpo["alertas"])
    _sin_veredicto(respuesta.text)


def test_un_campo_que_no_es_texto_no_entra(cliente_tool: TestClient) -> None:
    pedido = _pedido(tercero={"nombre": "Ana", "patente": "RR099ZZ"})
    respuesta = _post(cliente_tool, pedido)
    assert respuesta.status_code == 422
    assert respuesta.json()["status_code"] == 422


def test_falta_un_parametro_es_422(cliente_tool: TestClient) -> None:
    pedido = _pedido()
    del pedido["formato_legajo"]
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
    assert "/api/v1/legajos/{clm_id}" in rutas
    assert "/api/v1/fotos/{foto_id}" in rutas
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
