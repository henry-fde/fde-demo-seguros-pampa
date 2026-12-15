"""El directorio de trabajo de las pruebas es la raíz del proyecto."""

import urllib.request
from collections.abc import Iterator
from typing import Any
from urllib.parse import urlparse

import pytest
from fastapi.testclient import TestClient

from pampa.api import crear_app
from pampa.catalogo import cargar_catalogo
from pampa.config import Ajustes
from pampa.modelos import Catalogo
from tests.fabrica import DATOS, RAIZ


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    expresion = config.option.markexpr or ""
    if "langfuse_vivo" in expresion and "not langfuse_vivo" not in expresion:
        return
    salto = pytest.mark.skip(reason="desactivada por defecto; corre pytest -m langfuse_vivo")
    for item in items:
        if item.get_closest_marker("langfuse_vivo"):
            item.add_marker(salto)


@pytest.fixture(autouse=True)
def _en_la_raiz(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(RAIZ)


@pytest.fixture(autouse=True)
def _aislar_langfuse(monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest) -> None:
    """Las pruebas no usan LANGFUSE_* del .env ni llaman a Langfuse Cloud."""
    if request.node.get_closest_marker("langfuse_vivo"):
        return
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-lf-suite")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-lf-suite")
    monkeypatch.setenv("LANGFUSE_BASE_URL", "http://127.0.0.1:9")
    monkeypatch.setenv("LANGFUSE_HOST", "")
    if request.node.get_closest_marker("langfuse_exportador") is None:
        monkeypatch.setattr("pampa.trazas._langfuse", lambda *_args, **_kwargs: None)
    original = urllib.request.urlopen

    def _urlopen(*args: Any, **kwargs: Any) -> Any:
        pedido = args[0] if args else kwargs.get("url")
        url = pedido.full_url if isinstance(pedido, urllib.request.Request) else str(pedido)
        host = (urlparse(url).hostname or "").lower()
        if host.endswith("langfuse.com"):
            raise AssertionError("la suite no debe llamar a Langfuse")
        return original(*args, **kwargs)

    monkeypatch.setattr(urllib.request, "urlopen", _urlopen)


@pytest.fixture
def catalogo() -> Catalogo:
    return cargar_catalogo(DATOS / "documentos_por_tipo.yaml")


@pytest.fixture
def cliente() -> Iterator[TestClient]:
    aplicacion = crear_app(Ajustes(nivel_log="WARNING", dir_datos=str(DATOS)))
    with TestClient(aplicacion) as cliente_http:
        yield cliente_http
