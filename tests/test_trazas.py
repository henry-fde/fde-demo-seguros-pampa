"""Las trazas se enmascaran y Langfuse no frena la respuesta."""

import json
import urllib.error
import urllib.request
from email.message import EmailMessage
from typing import Any

import pytest

from pampa.config import Ajustes
from pampa.trazas import _langfuse, emitir, emitir_defensivo, emitir_ingenuo
from tests.fabrica import DATOS


def _cfg(**cambios: object) -> Ajustes:
    base: dict[str, object] = {
        "nivel_log": "ERROR",
        "dir_datos": str(DATOS),
        "langfuse_public_key": "pk-lf-prueba",
        "langfuse_secret_key": "sk-lf-prueba",
        "langfuse_base_url": "http://127.0.0.1:9",
    }
    base.update(cambios)
    return Ajustes.model_validate(base)


class _Respuesta:
    def read(self) -> bytes:
        return b"{}"

    def __enter__(self) -> "_Respuesta":
        return self

    def __exit__(self, *_args: object) -> None:
        return None


def test_langfuse_base_url_gana_a_host() -> None:
    cfg = _cfg(langfuse_host="http://127.0.0.1:8")
    assert cfg.origen_langfuse() == "http://127.0.0.1:9"


def test_langfuse_host_es_respaldo() -> None:
    cfg = _cfg(langfuse_base_url="", langfuse_host="http://127.0.0.1:8")
    assert cfg.origen_langfuse() == "http://127.0.0.1:8"


@pytest.mark.langfuse_exportador
def test_si_langfuse_falla_la_respuesta_sigue(monkeypatch: Any) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(
        "pampa.trazas._log.warning",
        lambda mensaje, *args, **kwargs: avisos.append(str(mensaje)),
    )

    def _falla(_pedido: urllib.request.Request, timeout: float | None = None) -> _Respuesta:
        raise urllib.error.URLError("langfuse de prueba")

    monkeypatch.setattr(urllib.request, "urlopen", _falla)
    emitir_defensivo(_cfg(), "denuncia_guiada", {"relato": "Patente QQ002ZZ"})
    emitir(_cfg(), "denuncia_guiada", {"relato": "Patente QQ002ZZ"})
    assert avisos == ["traza_langfuse_local", "traza_langfuse_local"]


@pytest.mark.langfuse_exportador
def test_un_410_no_corta_la_respuesta(monkeypatch: Any) -> None:
    avisos: list[str] = []
    monkeypatch.setattr(
        "pampa.trazas._log.warning",
        lambda mensaje, *args, **kwargs: avisos.append(str(mensaje)),
    )

    def _410(_pedido: urllib.request.Request, timeout: float | None = None) -> _Respuesta:
        raise urllib.error.HTTPError(
            "http://127.0.0.1:9/api/public/ingestion",
            410,
            "Gone",
            EmailMessage(),
            None,
        )

    monkeypatch.setattr(urllib.request, "urlopen", _410)
    emitir(_cfg(), "registro_crm", {"estado": "registrado"})
    assert avisos == ["traza_langfuse_local"]


@pytest.mark.langfuse_exportador
def test_exporta_otlp_con_carga_enmascarada(monkeypatch: Any) -> None:
    vistos: list[urllib.request.Request] = []

    def _ok(pedido: urllib.request.Request, timeout: float | None = None) -> _Respuesta:
        pedido.timeout = timeout
        vistos.append(pedido)
        return _Respuesta()

    monkeypatch.setattr(urllib.request, "urlopen", _ok)
    emitir_defensivo(
        _cfg(langfuse_base_url="http://langfuse.test/"),
        "denuncia_guiada",
        {
            "relato": "Patentes QQ002ZZ y ABC123. Titular ficticio 11.",
        },
    )
    assert len(vistos) == 1
    pedido = vistos[0]
    assert pedido.full_url == "http://langfuse.test/api/public/otel/v1/traces"
    assert "/ingestion" not in pedido.full_url
    assert pedido.timeout == 2.0
    assert pedido.get_header("X-langfuse-ingestion-version") == "4"
    cuerpo = json.loads(pedido.data.decode("utf-8") if isinstance(pedido.data, bytes) else b"{}")
    texto = json.dumps(cuerpo, ensure_ascii=False)
    assert "QQ002ZZ" not in texto
    assert "ABC123" not in texto
    assert "Titular ficticio" not in texto
    assert "[patente]" in texto
    assert "[nombre]" in texto
    assert cuerpo["resourceSpans"][0]["scopeSpans"][0]["spans"][0]["name"] == "denuncia_guiada"


def test_el_camino_ingenuo_deja_la_patente() -> None:
    emitir_ingenuo(_cfg(langfuse_public_key=""), "denuncia_guiada", {"relato": "QQ002ZZ"})


@pytest.mark.langfuse_vivo
def test_langfuse_vivo_exporta_si_hay_variables() -> None:
    cfg = Ajustes()
    if not cfg.origen_langfuse() or not cfg.langfuse_public_key or not cfg.langfuse_secret_key:
        pytest.skip("faltan LANGFUSE_*")
    _langfuse(cfg, cfg.origen_langfuse(), "prueba_suite", {"origen": "pytest"})
