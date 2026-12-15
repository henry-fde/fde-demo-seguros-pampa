"""Trazas detrás de una interfaz. Langfuse es opcional y no frena la respuesta."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from base64 import b64encode
from typing import Any
from uuid import uuid4

from pampa.config import Ajustes
from pampa.enmascarar import enmascarar_estructura
from pampa.registro import logger_pampa

_log = logger_pampa("trazas")
_TIMEOUT_S = 2.0
_RUTA_OTLP = "/api/public/otel/v1/traces"


def emitir(cfg: Ajustes, nombre: str, carga: dict[str, Any]) -> None:
    # DEMO: cada traza se enmascara. La versión ingenua manda el texto crudo.
    # Para rehacer el error en vivo, cambia la llamada de abajo por emitir_ingenuo.
    # ponytail: [sacar emitir_ingenuo cuando cierre la demo de esta sesión]
    emitir_defensivo(cfg, nombre, carga)


def emitir_defensivo(cfg: Ajustes, nombre: str, carga: dict[str, Any]) -> None:
    _enviar(cfg, nombre, enmascarar_estructura(carga))


def emitir_ingenuo(cfg: Ajustes, nombre: str, carga: dict[str, Any]) -> None:
    """Deja patentes y nombres como llegaron."""
    _enviar(cfg, nombre, carga)


def _enviar(cfg: Ajustes, nombre: str, carga: dict[str, Any]) -> None:
    _log.info("traza", extra={"contexto": {"nombre": nombre, "carga": carga}})
    origen = cfg.origen_langfuse()
    if not origen or not cfg.langfuse_public_key or not cfg.langfuse_secret_key:
        return
    try:
        _langfuse(cfg, origen, nombre, carga)
    except (TimeoutError, urllib.error.URLError, OSError, ValueError):
        _log.warning("traza_langfuse_local")


def _lote_otlp(nombre: str, carga: dict[str, Any]) -> dict[str, Any]:
    ahora_ns = str(time.time_ns())
    entrada = json.dumps(carga, ensure_ascii=False)
    return {
        "resourceSpans": [
            {
                "resource": {
                    "attributes": [
                        {"key": "service.name", "value": {"stringValue": "pampa"}},
                    ]
                },
                "scopeSpans": [
                    {
                        "spans": [
                            {
                                "traceId": uuid4().hex,
                                "spanId": uuid4().hex[:16],
                                "name": nombre,
                                "startTimeUnixNano": ahora_ns,
                                "endTimeUnixNano": ahora_ns,
                                "attributes": [
                                    {
                                        "key": "langfuse.observation.input",
                                        "value": {"stringValue": entrada},
                                    },
                                    {
                                        "key": "langfuse.observation.type",
                                        "value": {"stringValue": "span"},
                                    },
                                ],
                            }
                        ]
                    }
                ],
            }
        ]
    }


def _langfuse(cfg: Ajustes, origen: str, nombre: str, carga: dict[str, Any]) -> None:
    crudo = json.dumps(_lote_otlp(nombre, carga)).encode("utf-8")
    token = b64encode(f"{cfg.langfuse_public_key}:{cfg.langfuse_secret_key}".encode()).decode(
        "ascii"
    )
    pedido = urllib.request.Request(
        origen.rstrip("/") + _RUTA_OTLP,
        data=crudo,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Basic {token}",
            "x-langfuse-ingestion-version": "4",
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=_TIMEOUT_S) as respuesta:
        respuesta.read()
