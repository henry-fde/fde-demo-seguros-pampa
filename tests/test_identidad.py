"""Identidad del liquidador y rotación del secreto de la tool. Sin Keycloak publicado."""

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest
import yaml
from fastapi.testclient import TestClient
from httpx import Response

from pampa.api import crear_app
from pampa.config import Ajustes
from pampa.identidad import (
    ErrorDeIdentidad,
    FichaToken,
    Fuentes,
    LecturaCrm,
    MemoriaIngenua,
    PedidoAcceso,
    autorizar,
    autorizar_defensivo,
    autorizar_ingenuo,
    consultar_keycloak,
    ficha_de,
    leer_legajo_crm,
    legajo_consultado,
    secretos_vigentes,
    token_de_autorizacion,
)
from tests.fabrica import DATOS

HEADER = "x-faro-tool-secret"
SECRETO = "secreto-de-prueba"
ISSUER = "https://idp.example.test/realms/seguros-pampa"
CLIENTE = "pampa-liquidadores"
SECRETO_CLIENTE = "secreto-de-cliente-de-prueba"
TOKEN = "TokenFicticioQueNoVaAlLog"
DEN = "DEN-ABC12"
_DOCS = "registro_conductor, cedula_vehiculo, fotos_danos"


def _ajustes(**cambios: object) -> Ajustes:
    base: dict[str, object] = {
        "entorno": "local",
        "nivel_log": "ERROR",
        "dir_datos": str(DATOS),
        "tool_secret_header": HEADER,
        "tool_secret": SECRETO,
        "oidc_issuer": ISSUER,
        "oidc_client_id": CLIENTE,
        "oidc_client_secret": SECRETO_CLIENTE,
        "crm_url": "",
    }
    base.update(cambios)
    return Ajustes.model_validate(base)


def _pedido() -> dict[str, object]:
    return {
        "poliza_o_patente": "POL-4G5JJ",
        "tipo_siniestro": "granizo",
        "fecha_siniestro": "2026-04-03",
        "relato": "Cayó granizo sobre el capó del auto de muestra.",
        "tercero": "ninguno",
        "documentos_declarados": _DOCS,
        "formato_legajo": "generico",
    }


def _ficha(
    activo: bool = True,
    roles: tuple[str, ...] = ("liquidador",),
    issuer: str = ISSUER,
    cliente: str = CLIENTE,
) -> FichaToken:
    if not activo:
        return FichaToken.inactiva()
    return FichaToken(True, issuer, cliente, (), roles)


def _fuentes(
    cfg: Ajustes,
    consultar: Callable[[str], FichaToken] | None = None,
    memoria: MemoriaIngenua | None = None,
    directorio: Path | None = None,
) -> Fuentes:
    def muerto(token: str) -> FichaToken:
        raise AssertionError(token)

    return Fuentes(
        cfg,
        directorio,
        consultar if consultar is not None else muerto,
        memoria if memoria is not None else MemoriaIngenua(),
    )


def _app(
    cfg: Ajustes,
    consultar: Callable[[str], FichaToken] | None = None,
    leer: Callable[[str], LecturaCrm] | None = None,
) -> TestClient:
    aplicacion = crear_app(cfg)
    if consultar is not None:
        aplicacion.state.consultar_token = consultar
    if leer is not None:
        aplicacion.state.leer_legajo = leer
    return TestClient(aplicacion)


def _post(cliente: TestClient, secreto: str) -> Response:
    return cast(
        Response,
        cliente.post("/api/v1/denuncias/guiada", json=_pedido(), headers={HEADER: secreto}),
    )


def _legajo_ok(clm_id: str) -> LecturaCrm:
    return LecturaCrm(200, "CRM-ABC12", {"CLM_ID": clm_id, "patente_del_vehiculo": "QQ025ZZ"})


def test_la_variable_acepta_los_dos_valores_y_despues_solo_el_nuevo() -> None:
    cfg = _ajustes(entorno="produccion", tool_secret="secreto-viejo, secreto-nuevo")
    pedido_viejo = PedidoAcceso("secreto-viejo", "", "tool")
    pedido_nuevo = PedidoAcceso("secreto-nuevo", "", "tool")
    fuentes = _fuentes(cfg)
    assert autorizar(pedido_viejo, fuentes).status == 200
    assert autorizar(pedido_nuevo, fuentes).status == 200
    cfg.tool_secret = "secreto-nuevo"
    assert autorizar(pedido_viejo, fuentes).status == 401
    assert autorizar(pedido_nuevo, fuentes).status == 200


def test_la_version_ingenua_sigue_aceptando_el_valor_viejo() -> None:
    cfg = _ajustes(entorno="produccion", tool_secret="secreto-viejo,secreto-nuevo")
    memoria = MemoriaIngenua()
    fuentes = _fuentes(cfg, memoria=memoria)
    pedido = PedidoAcceso("secreto-viejo", "", "tool")
    assert autorizar_ingenuo(pedido, fuentes).status == 200
    cfg.tool_secret = "secreto-nuevo"
    assert autorizar_ingenuo(pedido, fuentes).status == 200
    assert autorizar_defensivo(pedido, fuentes).status == 401


def test_el_camino_por_defecto_deja_fuera_el_secreto_revocado(tmp_path: Path) -> None:
    directorio = _copiar_datos(tmp_path)
    _escribir(directorio, ["secreto-demo-alfa", "secreto-demo-beta"])
    cfg = _ajustes(tool_secret="", dir_datos=str(directorio))
    memoria = MemoriaIngenua()
    fuentes = _fuentes(cfg, memoria=memoria, directorio=directorio)
    pedido = PedidoAcceso("secreto-demo-alfa", "", "tool")
    assert autorizar(pedido, fuentes).status == 200
    _escribir(directorio, ["secreto-demo-beta"])
    assert autorizar(pedido, fuentes).status == 401
    assert autorizar(PedidoAcceso("secreto-demo-beta", "", "tool"), fuentes).status == 200


def test_la_version_ingenua_recuerda_el_secreto_del_archivo(tmp_path: Path) -> None:
    directorio = _copiar_datos(tmp_path)
    _escribir(directorio, ["secreto-demo-alfa"])
    cfg = _ajustes(tool_secret="", dir_datos=str(directorio))
    memoria = MemoriaIngenua()
    fuentes = _fuentes(cfg, memoria=memoria, directorio=directorio)
    pedido = PedidoAcceso("secreto-demo-alfa", "", "tool")
    assert autorizar_ingenuo(pedido, fuentes).status == 200
    _escribir(directorio, ["secreto-demo-beta"])
    assert autorizar_ingenuo(pedido, fuentes).status == 200
    assert autorizar_defensivo(pedido, fuentes).status == 401


def test_el_camino_por_defecto_vuelve_a_preguntar_el_token() -> None:
    estado = {"activo": True}
    llamadas: list[str] = []

    def consultar(token: str) -> FichaToken:
        llamadas.append(token)
        return _ficha(estado["activo"])

    cfg = _ajustes()
    memoria = MemoriaIngenua()
    fuentes = _fuentes(cfg, consultar, memoria)
    pedido = PedidoAcceso("", TOKEN, "legajo")
    assert autorizar(pedido, fuentes).status == 200
    estado["activo"] = False
    assert autorizar(pedido, fuentes).status == 401
    assert llamadas == [TOKEN, TOKEN]


def test_la_version_ingenua_no_vuelve_a_preguntar_el_token() -> None:
    estado = {"activo": True}
    llamadas: list[str] = []

    def consultar(token: str) -> FichaToken:
        llamadas.append(token)
        return _ficha(estado["activo"])

    memoria = MemoriaIngenua()
    fuentes = _fuentes(_ajustes(), consultar, memoria)
    pedido = PedidoAcceso("", TOKEN, "legajo")
    assert autorizar_ingenuo(pedido, fuentes).status == 200
    estado["activo"] = False
    assert autorizar_ingenuo(pedido, fuentes).status == 200
    assert llamadas == [TOKEN]
    assert autorizar_defensivo(pedido, fuentes).status == 401


def test_sin_rol_es_403_y_otro_realm_es_401() -> None:
    cfg = _ajustes()
    sin_rol = _fuentes(cfg, lambda _token: _ficha(roles=()))
    assert autorizar(PedidoAcceso("", TOKEN, "legajo"), sin_rol).status == 403
    otro = _fuentes(
        cfg,
        lambda _token: _ficha(issuer="https://idp.example.test/realms/energia-litoral"),
    )
    decision = autorizar(PedidoAcceso("", TOKEN, "legajo"), otro)
    assert decision.status == 401
    assert decision.motivo == "issuer_ajeno"


def test_la_audiencia_alcanza_si_no_viene_azp() -> None:
    ficha = FichaToken(True, ISSUER, "", (CLIENTE,), ("liquidador",))
    fuentes = _fuentes(_ajustes(), lambda _token: ficha)
    assert autorizar(PedidoAcceso("", TOKEN, "legajo"), fuentes).status == 200


def test_otro_cliente_no_ve_el_legajo() -> None:
    fuentes = _fuentes(_ajustes(), lambda _token: _ficha(cliente="fde-c1-equipo-1"))
    decision = autorizar(PedidoAcceso("", TOKEN, "legajo"), fuentes)
    assert decision.status == 403
    assert decision.motivo == "cliente_ajeno"


def test_sin_configuracion_no_consulta_a_keycloak() -> None:
    llamadas: list[str] = []

    def consultar(token: str) -> FichaToken:
        llamadas.append(token)
        return _ficha()

    cfg = _ajustes(oidc_issuer="", oidc_client_secret="")
    decision = autorizar(PedidoAcceso("", TOKEN, "legajo"), _fuentes(cfg, consultar))
    assert decision.status == 401
    assert decision.motivo == "sin_configuracion"
    assert llamadas == []


def test_keycloak_caido_no_abre_el_legajo() -> None:
    def consultar(_token: str) -> FichaToken:
        raise ErrorDeIdentidad

    decision = autorizar(PedidoAcceso("", TOKEN, "legajo"), _fuentes(_ajustes(), consultar))
    assert decision.status == 401
    assert decision.motivo == "identidad_no_disponible"


def test_la_introspeccion_no_sale_si_no_hay_issuer() -> None:
    cfg = _ajustes(oidc_issuer="", oidc_client_secret="")
    with pytest.raises(ErrorDeIdentidad):
        consultar_keycloak(cfg, TOKEN, timeout=0.1)


def test_ficha_inactiva_aunque_traiga_un_rol() -> None:
    ficha = ficha_de(
        {
            "active": False,
            "iss": ISSUER,
            "azp": CLIENTE,
            "realm_access": {"roles": ["liquidador"]},
        }
    )
    assert ficha.activo is False
    assert ficha.roles == ()


def test_ficha_activa_lee_audiencia_y_rol() -> None:
    ficha = ficha_de(
        {
            "active": True,
            "iss": ISSUER,
            "aud": [CLIENTE, "otra-cosa"],
            "realm_access": {"roles": ["liquidador", 3]},
        }
    )
    assert ficha.activo is True
    assert ficha.audiencia == (CLIENTE, "otra-cosa")
    assert ficha.roles == ("liquidador",)


def test_el_bearer_se_lee_sin_guardar_un_token_enorme() -> None:
    assert token_de_autorizacion(f"Bearer {TOKEN}") == TOKEN
    assert token_de_autorizacion(f"bearer {TOKEN}") == TOKEN
    assert token_de_autorizacion(TOKEN) == ""
    assert token_de_autorizacion("Bearer " + ("x" * 9000)) == ""


def test_sin_crm_no_hay_legajo() -> None:
    assert leer_legajo_crm("", DEN).status == 503
    assert legajo_consultado(LecturaCrm(200, "malo", {"CLM_ID": DEN})) is None
    visto = legajo_consultado(_legajo_ok(DEN))
    assert visto is not None
    assert visto.id_crm == "CRM-ABC12"


def test_produccion_ignora_el_yaml() -> None:
    cfg = _ajustes(entorno="produccion", tool_secret=SECRETO)
    vigentes = secretos_vigentes(cfg, DATOS)
    assert SECRETO in vigentes
    assert "secreto-demo-alfa" not in vigentes
    with _app(cfg) as cliente:
        assert _post(cliente, "secreto-demo-alfa").status_code == 401
        assert _post(cliente, SECRETO).status_code == 200


def test_el_yaml_local_abre_la_tool_y_se_revoca_en_la_llamada_siguiente(tmp_path: Path) -> None:
    directorio = _copiar_datos(tmp_path)
    _escribir(directorio, ["secreto-demo-alfa", "secreto-demo-beta"])
    cfg = _ajustes(tool_secret="", dir_datos=str(directorio))
    with _app(cfg) as cliente:
        assert _post(cliente, "secreto-demo-alfa").status_code == 200
        assert _post(cliente, "secreto-demo-beta").status_code == 200
        _escribir(directorio, ["secreto-demo-beta"])
        revocado = _post(cliente, "secreto-demo-alfa")
        sigue = _post(cliente, "secreto-demo-beta")
    assert revocado.status_code == 401
    assert revocado.json() == {"detail": "No autorizado.", "status_code": 401}
    assert sigue.status_code == 200


def test_sin_token_no_se_consulta_el_legajo() -> None:
    def leer(clm_id: str) -> LecturaCrm:
        raise AssertionError(clm_id)

    with _app(_ajustes(), lambda _token: _ficha(), leer) as cliente:
        respuesta = cliente.get(f"/api/v1/legajos/{DEN}")
    assert respuesta.status_code == 401
    assert respuesta.json() == {"detail": "No autorizado.", "status_code": 401}


def test_el_liquidador_ve_el_legajo_y_otro_rol_no() -> None:
    with _app(_ajustes(), lambda _token: _ficha(), _legajo_ok) as cliente:
        visto = cliente.get(f"/api/v1/legajos/{DEN}", headers={"Authorization": f"Bearer {TOKEN}"})
    assert visto.status_code == 200
    assert visto.json()["id_crm"] == "CRM-ABC12"
    assert visto.json()["legajo"]["CLM_ID"] == DEN
    with _app(_ajustes(), lambda _token: _ficha(roles=()), _legajo_ok) as cliente:
        negado = cliente.get(f"/api/v1/legajos/{DEN}", headers={"Authorization": f"Bearer {TOKEN}"})
    assert negado.status_code == 403
    assert negado.json() == {
        "detail": "No tienes permiso para ver este legajo.",
        "status_code": 403,
    }


def test_un_id_mal_formado_no_llega_al_crm() -> None:
    vistos: list[str] = []

    def leer(clm_id: str) -> LecturaCrm:
        vistos.append(clm_id)
        return LecturaCrm(404)

    with _app(_ajustes(), lambda _token: _ficha(), leer) as cliente:
        malo = cliente.get("/api/v1/legajos/no-es", headers={"Authorization": f"Bearer {TOKEN}"})
        ausente = cliente.get(
            "/api/v1/legajos/DEN-NOEST",
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
    assert malo.status_code == 404
    assert ausente.status_code == 404
    assert vistos == ["DEN-NOEST"]


def test_sin_crm_configurado_responde_503() -> None:
    cfg = _ajustes(crm_url="")
    with _app(cfg, lambda _token: _ficha()) as cliente:
        respuesta = cliente.get(
            f"/api/v1/legajos/{DEN}", headers={"Authorization": f"Bearer {TOKEN}"}
        )
    assert respuesta.status_code == 503
    assert respuesta.json()["detail"] == "No se pudo consultar el legajo."


def test_el_log_no_trae_token_ni_secreto_ni_patente(
    capsys: pytest.CaptureFixture[str],
) -> None:
    cfg = _ajustes(nivel_log="INFO")
    relato = "RelatoFicticioQueNoVaAlLog"
    with _app(cfg, lambda _token: _ficha(activo=False), _legajo_ok) as cliente:
        tool = cliente.post(
            "/api/v1/denuncias/guiada",
            json=_pedido() | {"relato": relato},
            headers={HEADER: "SecretoFicticioQueNoVaAlLog"},
        )
        legajo = cliente.get(f"/api/v1/legajos/{DEN}", headers={"Authorization": f"Bearer {TOKEN}"})
    assert tool.status_code == 401
    assert legajo.status_code == 401
    err = capsys.readouterr().err
    assert "SecretoFicticioQueNoVaAlLog" not in err
    assert TOKEN not in err
    assert SECRETO_CLIENTE not in err
    assert relato not in err
    assert "QQ025ZZ" not in err
    assert "secreto_rechazado" in err
    assert "identidad_rechazada" in err


def _copiar_datos(tmp_path: Path) -> Path:
    destino = tmp_path / "data"
    shutil.copytree(DATOS, destino)
    return destino


def _escribir(directorio: Path, activos: list[str]) -> None:
    ruta = directorio / "secretos_tool.yaml"
    ruta.write_text(yaml.safe_dump({"activos": activos}, allow_unicode=True), encoding="utf-8")
