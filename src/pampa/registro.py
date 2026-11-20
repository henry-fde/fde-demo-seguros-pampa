"""Logging JSON a stderr. No incluye relatos, nombres ni patentes."""

import json
import logging
import sys
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any

contexto_pedido: ContextVar[str] = ContextVar("contexto_pedido", default="-")


class FormatoJson(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        carga: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "nivel": record.levelname,
            "mensaje": record.getMessage(),
            "logger": record.name,
            "request_id": contexto_pedido.get(),
        }
        extra = getattr(record, "contexto", None)
        if isinstance(extra, dict):
            carga["contexto"] = extra
        if record.exc_info and record.levelno >= logging.ERROR:
            tipo = record.exc_info[0]
            carga["error"] = tipo.__name__ if tipo is not None else "error"
        return json.dumps(carga, ensure_ascii=False)


def configurar_registro(nivel: str) -> None:
    logger = logging.getLogger("pampa")
    logger.handlers.clear()
    logger.setLevel(nivel.upper())
    salida = logging.StreamHandler(sys.stderr)
    salida.setFormatter(FormatoJson())
    logger.addHandler(salida)
    logger.propagate = False


def logger_pampa(nombre: str) -> logging.Logger:
    return logging.getLogger(f"pampa.{nombre}")
