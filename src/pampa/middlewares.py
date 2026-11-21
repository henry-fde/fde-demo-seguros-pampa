"""Cabeceras, tope de pedidos e identificador de request."""

import time
from uuid import uuid4

from starlette.datastructures import MutableHeaders
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from pampa.registro import contexto_pedido, logger_pampa

_log = logger_pampa("http")


class IdentificadorDePedido:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        ficha = contexto_pedido.set(uuid4().hex[:12])
        try:
            await self.app(scope, receive, send)
        finally:
            contexto_pedido.reset(ficha)


class CabecerasDeSeguridad:
    def __init__(self, app: ASGIApp, entorno: str) -> None:
        self.app = app
        self.entorno = entorno

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        async def enviar(mensaje: Message) -> None:
            if mensaje["type"] == "http.response.start":
                headers = MutableHeaders(scope=mensaje)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
                if self.entorno == "produccion":
                    headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
            await send(mensaje)

        await self.app(scope, receive, enviar)


class LimiteDeTasa:
    # ponytail: [mover el tope a la puerta de entrada si el servicio deja de ser un solo proceso]
    def __init__(self, app: ASGIApp, limite: int) -> None:
        self.app = app
        self.limite = limite
        self._marcas: dict[str, list[float]] = {}

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if scope.get("path") == "/api/v1/salud":
            await self.app(scope, receive, send)
            return
        cliente = scope.get("client")
        ip = cliente[0] if isinstance(cliente, tuple) and cliente else "local"
        ahora = time.monotonic()
        marcas = [marca for marca in self._marcas.get(ip, []) if ahora - marca < 60]
        if len(marcas) >= self.limite:
            _log.warning("limite_superado")
            respuesta = JSONResponse(
                status_code=429,
                content={"detail": "Demasiadas solicitudes.", "status_code": 429},
            )
            await respuesta(scope, receive, send)
            return
        marcas.append(ahora)
        self._marcas[ip] = marcas
        await self.app(scope, receive, send)
