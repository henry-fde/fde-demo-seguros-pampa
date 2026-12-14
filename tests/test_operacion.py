"""Eventos operativos en emitir: CRM, secreto, identidad y fotos."""

from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from pampa.api import crear_app
from pampa.config import Ajustes
from pampa.crm_cliente import ErrorDeRed, RespuestaHttp, entregar
from pampa.fotos import enlace, guardar_defensivo, reservar
from pampa.identidad import FichaToken
from pampa.modelos import PedidoGuiado
from tests.fabrica import DATOS
from tests.test_fotos import _BYTES, _FIRMA, _almacen
from tests.test_guiada import HEADER, SECRETO, _pedido, _post

_ISSUER = "https://idp.example.test/realms/seguros-pampa"


def _cfg(tmp: Path | None = None) -> Ajustes:
    return Ajustes(
        entorno="local",
        nivel_log="ERROR",
        dir_datos=str(DATOS),
        tool_secret_header=HEADER,
        tool_secret=SECRETO,
        foto_firma=_FIRMA,
        foto_dir=str((tmp or Path(".")) / "fotos"),
        api_publica="http://127.0.0.1:8000",
        oidc_issuer=_ISSUER,
        oidc_client_id="pampa-liquidadores",
        oidc_client_secret="client-secret-de-prueba",
    )


def _captura(monkeypatch: pytest.MonkeyPatch, destino: str) -> list[tuple[str, dict[str, Any]]]:
    vistos: list[tuple[str, dict[str, Any]]] = []

    def falso(_cfg: Ajustes, nombre: str, carga: dict[str, Any]) -> None:
        vistos.append((nombre, carga))

    monkeypatch.setattr(destino, falso)
    return vistos


def test_secreto_invalido_emite_sin_patente(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    vistos = _captura(monkeypatch, "pampa.api.emitir")
    with TestClient(crear_app(_cfg(tmp_path))) as cliente:
        respuesta = cliente.post("/api/v1/denuncias/guiada", json=_pedido())
    assert respuesta.status_code == 401
    nombres = [nombre for nombre, _carga in vistos]
    assert "secreto_rechazado" in nombres
    for _nombre, carga in vistos:
        texto = str(carga)
        assert "QQ002ZZ" not in texto
        assert SECRETO not in texto


def test_crm_caido_emite_registro_y_latencia(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    vistos_crm = _captura(monkeypatch, "pampa.crm_cliente.emitir")
    vistos_api = _captura(monkeypatch, "pampa.api.emitir")

    def enviar(_cuerpo: dict[str, Any]) -> RespuestaHttp:
        raise ErrorDeRed("conexion")

    pedido = PedidoGuiado.model_validate(
        _pedido(
            formato_legajo="crm",
            documentos_declarados="registro_conductor, cedula_vehiculo, fotos_danos:FOTO-7K2QP",
        )
    )
    resultado = entregar(
        DATOS,
        pedido,
        crm_url="http://127.0.0.1:9",
        enviar=enviar,
        dormir=lambda _s: None,
        cfg=_cfg(tmp_path),
    )
    assert resultado.registro.estado == "no_registrado"
    assert resultado.registro.codigo == "conexion"
    assert any(
        nombre == "registro_crm"
        and carga.get("codigo") == "conexion"
        and carga.get("estado") == "no_registrado"
        and "duracion_ms" in carga
        for nombre, carga in vistos_crm
    )
    app = crear_app(_cfg(tmp_path))
    app.state.enviar_crm = enviar
    with TestClient(app) as cliente:
        respuesta = _post(
            cliente,
            _pedido(
                formato_legajo="crm",
                documentos_declarados="registro_conductor, cedula_vehiculo, fotos_danos:FOTO-7K2QP",
            ),
        )
    assert respuesta.status_code == 200
    assert any(nombre == "latencia_pedido" for nombre, _carga in vistos_api)
    for _nombre, carga in vistos_crm + vistos_api:
        assert "QQ002ZZ" not in str(carga)


def test_identidad_sin_token_emite(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    vistos = _captura(monkeypatch, "pampa.api.emitir")
    with TestClient(crear_app(_cfg(tmp_path))) as cliente:
        respuesta = cliente.get("/api/v1/legajos/DEN-AAAAA")
    assert respuesta.status_code == 401
    assert any(
        nombre == "identidad_rechazada" and carga.get("motivo") == "sin_token"
        for nombre, carga in vistos
    )


def test_foto_vencida_emite_motivo(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    vistos = _captura(monkeypatch, "pampa.api.emitir")
    app = crear_app(_cfg(tmp_path))
    app.state.consultar_token = lambda token: (
        FichaToken(True, _ISSUER, "pampa-liquidadores", (), ("liquidador",))
        if token == "tok-ok"
        else FichaToken.inactiva()
    )
    almacen = _almacen(tmp_path)
    foto_id = reservar(almacen)
    guardar_defensivo(almacen, foto_id, _BYTES)
    url = enlace(almacen, foto_id, "ver")
    query = parse_qs(urlparse(url).query)
    with TestClient(app) as cliente:
        respuesta = cliente.get(
            f"/api/v1/fotos/{foto_id}",
            params={"uso": "ver", "exp": "1", "sig": query["sig"][0]},
        )
    assert respuesta.status_code == 401
    assert any(
        nombre == "foto_enlace_rechazado" and carga.get("motivo") == "vencido"
        for nombre, carga in vistos
    )
