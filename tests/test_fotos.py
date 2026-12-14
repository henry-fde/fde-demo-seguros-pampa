"""Canal de fotos de Seguros Pampa: firma, tope y sin URL en el CRM."""

from collections.abc import Iterator
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from pampa.api import crear_app
from pampa.config import Ajustes
from pampa.crm import crear_crm
from pampa.crm_cliente import RespuestaHttp, entregar
from pampa.fotos import (
    AlmacenFotos,
    ajustar_defensivo,
    ajustar_ingenuo,
    enlace,
    guardar_defensivo,
    guardar_ingenuo,
    leer,
    leer_publico,
    reservar,
)
from pampa.guiar import guiar_denuncia
from pampa.identidad import FichaToken
from pampa.modelos import PedidoGuiado
from tests.fabrica import DATOS
from tests.test_guiada import HEADER, SECRETO, _pedido, _post

_ISSUER = "https://idp.example.test/realms/seguros-pampa"

_FIRMA = "firma-foto-prueba"
_BYTES = b"\xff\xd8\xff" + b"demo"


def _cfg(tmp: Path) -> Ajustes:
    return Ajustes(
        entorno="local",
        nivel_log="ERROR",
        dir_datos=str(DATOS),
        tool_secret_header=HEADER,
        tool_secret=SECRETO,
        foto_firma=_FIRMA,
        foto_dir=str(tmp / "fotos"),
        api_publica="http://127.0.0.1:8000",
        oidc_issuer=_ISSUER,
        oidc_client_id="pampa-liquidadores",
        oidc_client_secret="client-secret-de-prueba",
    )


def _almacen(tmp: Path) -> AlmacenFotos:
    return AlmacenFotos(
        raiz=tmp / "fotos",
        clave=_FIRMA,
        api_publica="http://127.0.0.1:8000",
    )


@pytest.fixture
def cliente_fotos(tmp_path: Path) -> Iterator[TestClient]:
    app = crear_app(_cfg(tmp_path))
    app.state.consultar_token = lambda token: (
        FichaToken(True, _ISSUER, "pampa-liquidadores", (), ("liquidador",))
        if token == "tok-ok"
        else FichaToken(True, _ISSUER, "pampa-liquidadores", (), ())
        if token == "tok-no"
        else FichaToken.inactiva()
    )
    with TestClient(app) as cliente:
        yield cliente


def test_el_enlace_de_subida_no_sirve_para_ver(tmp_path: Path, cliente_fotos: TestClient) -> None:
    almacen = _almacen(tmp_path)
    foto_id = reservar(almacen)
    url = enlace(almacen, foto_id, "subir")
    partes = urlparse(url)
    query = parse_qs(partes.query)
    get = cliente_fotos.get(
        f"/api/v1/fotos/{foto_id}",
        params={"uso": query["uso"][0], "exp": query["exp"][0], "sig": query["sig"][0]},
    )
    assert get.status_code == 401
    put = cliente_fotos.put(
        f"/api/v1/fotos/{foto_id}",
        params={"uso": query["uso"][0], "exp": query["exp"][0], "sig": query["sig"][0]},
        content=_BYTES,
    )
    assert put.status_code == 200
    assert put.json()["id"] == foto_id
    assert "enlace_publico" not in put.json()
    assert leer(almacen, foto_id) == _BYTES


def test_sin_token_ni_firma_es_401(cliente_fotos: TestClient, tmp_path: Path) -> None:
    almacen = _almacen(tmp_path)
    foto_id = reservar(almacen)
    guardar_defensivo(almacen, foto_id, _BYTES)
    respuesta = cliente_fotos.get(f"/api/v1/fotos/{foto_id}")
    assert respuesta.status_code == 401


def test_el_liquidador_ve_la_foto(cliente_fotos: TestClient, tmp_path: Path) -> None:
    almacen = _almacen(tmp_path)
    foto_id = reservar(almacen)
    guardar_defensivo(almacen, foto_id, _BYTES)
    ok = cliente_fotos.get(
        f"/api/v1/fotos/{foto_id}",
        headers={"Authorization": "Bearer tok-ok"},
    )
    no = cliente_fotos.get(
        f"/api/v1/fotos/{foto_id}",
        headers={"Authorization": "Bearer tok-no"},
    )
    assert ok.status_code == 200
    assert ok.content == _BYTES
    assert no.status_code == 403


def test_el_enlace_firmado_de_ver_vence(tmp_path: Path, cliente_fotos: TestClient) -> None:
    almacen = _almacen(tmp_path)
    foto_id = reservar(almacen)
    guardar_defensivo(almacen, foto_id, _BYTES)
    mint = cliente_fotos.post(
        f"/api/v1/fotos/{foto_id}/enlace",
        headers={"Authorization": "Bearer tok-ok"},
    )
    assert mint.status_code == 200
    url = mint.json()["enlace"]
    partes = urlparse(url)
    query = parse_qs(partes.query)
    vigente = cliente_fotos.get(
        f"/api/v1/fotos/{foto_id}",
        params={"uso": query["uso"][0], "exp": query["exp"][0], "sig": query["sig"][0]},
    )
    vencido = cliente_fotos.get(
        f"/api/v1/fotos/{foto_id}",
        params={"uso": "ver", "exp": "1", "sig": query["sig"][0]},
    )
    assert vigente.status_code == 200
    assert vencido.status_code == 401


def test_la_tool_pide_el_canal_y_enmascara_la_patente(cliente_fotos: TestClient) -> None:
    respuesta = _post(cliente_fotos, _pedido())
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    paso = cuerpo["siguiente_paso"]
    assert "liquidador" in paso
    assert "canal de Seguros Pampa" in paso
    assert "FOTO-" in paso
    assert "uso=subir" in paso
    assert "uso=ver" not in paso
    assert cuerpo["legajo"]["patente_del_vehiculo"] == "****2ZZ"
    assert "QQ002ZZ" not in respuesta.text


def test_el_crm_guarda_la_patente_completa_y_rechaza_una_url(tmp_path: Path) -> None:
    pedido = PedidoGuiado.model_validate(
        _pedido(
            formato_legajo="crm",
            documentos_declarados="registro_conductor, cedula_vehiculo, fotos_danos:FOTO-7K2QP",
        )
    )
    enviados: list[dict[str, object]] = []

    def enviar(carga: dict[str, object]) -> RespuestaHttp:
        enviados.append(carga)
        return RespuestaHttp(
            201, {}, {"estado": "registrado", "id_crm": "CRM-AAAAA", "legajo": carga}
        )

    resultado = entregar(
        DATOS,
        pedido,
        crm_url="http://127.0.0.1:8001",
        enviar=enviar,
        dormir=lambda _s: None,
        cfg=_cfg(tmp_path),
    )
    assert enviados[0]["PAT_VEH"] == "QQ002ZZ"
    assert resultado.legajo is not None
    assert resultado.legajo["PAT_VEH"] == "****2ZZ"
    app = crear_crm(DATOS)
    with TestClient(app) as crm:
        url = {
            "tipo": "fotos_danos",
            "carga": "cargado",
            "referencia": "http://127.0.0.1:8000/api/v1/publico/fotos/FOTO-7K2QP",
        }
        cuerpo = dict(enviados[0])
        cuerpo["CLM_ID"] = "DEN-URL01"
        cuerpo["DOC_ADJ"] = [url]
        rechazo = crm.post("/api/v1/legajos", json=cuerpo)
    assert rechazo.status_code == 422


def test_guardar_ingenuo_deja_un_archivo_publico(tmp_path: Path, cliente_fotos: TestClient) -> None:
    almacen = _almacen(tmp_path)
    foto_id = reservar(almacen)
    url = guardar_ingenuo(almacen, foto_id, _BYTES)
    assert url is not None
    assert "publico" in url
    assert leer_publico(almacen, foto_id) == _BYTES
    abierto = cliente_fotos.get(f"/api/v1/publico/fotos/{foto_id}")
    assert abierto.status_code == 200
    guardar_defensivo(almacen, foto_id, _BYTES)
    cerrado = cliente_fotos.get("/api/v1/publico/fotos/FOTO-ZZZZZ")
    assert cerrado.status_code == 404


def test_ajustar_ingenuo_pone_la_url_en_el_legajo(tmp_path: Path) -> None:
    almacen = _almacen(tmp_path)
    defensivo = ajustar_defensivo(
        {"DOC_ADJ": [{"tipo": "fotos_danos", "carga": "cargado", "referencia": "FOTO-7K2QP"}]},
        almacen,
    )
    ingenuo = ajustar_ingenuo(
        {"DOC_ADJ": [{"tipo": "fotos_danos", "carga": "cargado", "referencia": "FOTO-7K2QP"}]},
        almacen,
    )
    docs_ok = defensivo["DOC_ADJ"]
    docs_url = ingenuo["DOC_ADJ"]
    assert isinstance(docs_ok, list) and isinstance(docs_url, list)
    primero_ok = docs_ok[0]
    primero_url = docs_url[0]
    assert isinstance(primero_ok, dict) and isinstance(primero_url, dict)
    assert primero_ok["referencia"] == "FOTO-7K2QP"
    assert str(primero_url["referencia"]).startswith("http://")


def test_guiar_sin_firma_no_inventa_un_enlace() -> None:
    pedido = PedidoGuiado.model_validate(_pedido())
    resultado = guiar_denuncia(DATOS, pedido)
    assert "liquidador" in resultado.siguiente_paso
    assert "http://" not in resultado.siguiente_paso
    assert resultado.legajo is not None
    assert resultado.legajo["patente_del_vehiculo"] == "****2ZZ"
