"""Las trazas se enmascaran y Langfuse no frena la respuesta."""

from typing import Any

from pampa.config import Ajustes
from pampa.trazas import emitir, emitir_defensivo, emitir_ingenuo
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


def test_langfuse_base_url_gana_a_host() -> None:
    cfg = _cfg(langfuse_host="http://127.0.0.1:8")
    assert cfg.origen_langfuse() == "http://127.0.0.1:9"


def test_langfuse_host_es_respaldo() -> None:
    cfg = _cfg(langfuse_base_url="", langfuse_host="http://127.0.0.1:8")
    assert cfg.origen_langfuse() == "http://127.0.0.1:8"


def test_si_langfuse_falla_la_respuesta_sigue(caplog: Any) -> None:
    emitir_defensivo(_cfg(), "denuncia_guiada", {"relato": "Patente QQ002ZZ"})
    emitir(_cfg(), "denuncia_guiada", {"relato": "Patente QQ002ZZ"})


def test_el_camino_ingenuo_deja_la_patente() -> None:
    emitir_ingenuo(_cfg(langfuse_public_key=""), "denuncia_guiada", {"relato": "QQ002ZZ"})
