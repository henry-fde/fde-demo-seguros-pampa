"""Trazas detrás de una interfaz. Langfuse es opcional y no frena la respuesta."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from base64 import b64encode
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from pampa.config import Ajustes
from pampa.enmascarar import enmascarar_estructura
from pampa.registro import logger_pampa

_log = logger_pampa("trazas")
_TIMEOUT_S = 2.0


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


def _langfuse(cfg: Ajustes, origen: str, nombre: str, carga: dict[str, Any]) -> None:
    ahora = datetime.now(UTC).isoformat()
    lote = {
        "batch": [
            {
                "id": str(uuid4()),
                "timestamp": ahora,
                "type": "trace-create",
                "body": {
                    "id": str(uuid4()),
                    "name": nombre,
                    "timestamp": ahora,
                    "input": carga,
                },
            }
        ]
    }
    crudo = json.dumps(lote).encode("utf-8")
    token = b64encode(f"{cfg.langfuse_public_key}:{cfg.langfuse_secret_key}".encode()).decode(
        "ascii"
    )
    pedido = urllib.request.Request(
        origen + "/api/public/ingestion",
        data=crudo,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Basic {token}",
        },
        method="POST",
    )
    with urllib.request.urlopen(pedido, timeout=_TIMEOUT_S) as respuesta:
        respuesta.read()
