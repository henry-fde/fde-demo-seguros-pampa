"""El directorio de trabajo de las pruebas es la raíz del proyecto."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from pampa.api import crear_app
from pampa.catalogo import cargar_catalogo
from pampa.config import Ajustes
from pampa.modelos import Catalogo
from tests.fabrica import DATOS, RAIZ


@pytest.fixture(autouse=True)
def _en_la_raiz(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(RAIZ)


@pytest.fixture
def catalogo() -> Catalogo:
    return cargar_catalogo(DATOS / "documentos_por_tipo.yaml")


@pytest.fixture
def cliente() -> Iterator[TestClient]:
    aplicacion = crear_app(Ajustes(nivel_log="WARNING", dir_datos=str(DATOS)))
    with TestClient(aplicacion) as cliente_http:
        yield cliente_http
