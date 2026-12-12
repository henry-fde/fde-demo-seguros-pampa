"""API de pre-validación. En producción solo quedan la tool guiada y la salud."""

import hashlib
import hmac
import time
from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from pampa.config import Ajustes
from pampa.crm_cliente import Enviador, entregar
from pampa.middlewares import CabecerasDeSeguridad, IdentificadorDePedido, LimiteDeTasa
from pampa.modelos import PedidoGuiado, PedidoRevision, ResultadoGuiado, ResultadoRevision, Salud
from pampa.registro import configurar_registro, logger_pampa
from pampa.rutas import directorio_datos
from pampa.servicio import DenunciaNoEncontrada, revisar_denuncia_recibida, revisar_por_id

_log = logger_pampa("api")


def crear_app(ajustes: Ajustes | None = None) -> FastAPI:
    cfg = ajustes if ajustes is not None else Ajustes()
    configurar_registro(cfg.nivel_log)
    publicada = cfg.entorno == "produccion"
    app = FastAPI(
        title="Pre-validación de denuncias",
        version="0.1.0",
        description=(
            "Pre-valida el legajo de una denuncia de auto. "
            "No decide la cobertura: deja el caso para una persona."
        ),
        docs_url=None,
        redoc_url=None,
        openapi_url=None if publicada else "/openapi.json",
    )
    app.state.ajustes = cfg
    # El último middleware agregado queda afuera.
    app.add_middleware(LimiteDeTasa, limite=cfg.limite_por_minuto)
    if not publicada:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=cfg.origenes(),
            allow_credentials=False,
            allow_methods=["POST", "GET", "OPTIONS"],
            allow_headers=["Content-Type", "Accept"],
        )
    app.add_middleware(IdentificadorDePedido)
    app.add_middleware(CabecerasDeSeguridad, entorno=cfg.entorno)

    @app.exception_handler(StarletteHTTPException)
    async def error_http(_pedido: Request, exc: StarletteHTTPException) -> JSONResponse:
        detalle = (
            exc.detail if isinstance(exc.detail, str) else "No se pudo completar la solicitud."
        )
        return JSONResponse(status_code=exc.status_code, content=_cuerpo(detalle, exc.status_code))

    @app.exception_handler(RequestValidationError)
    async def error_validacion(pedido: Request, _exc: RequestValidationError) -> JSONResponse:
        if pedido.url.path.endswith("/guiada"):
            detalle = "El cuerpo no cumple el esquema de la denuncia guiada."
        else:
            detalle = "El cuerpo no cumple el esquema de revisión."
        return JSONResponse(status_code=422, content=_cuerpo(detalle, 422))

    @app.exception_handler(Exception)
    async def error_no_controlado(_pedido: Request, exc: Exception) -> JSONResponse:
        _log.error("error_no_controlado", extra={"contexto": {"tipo": type(exc).__name__}})
        return JSONResponse(
            status_code=500,
            content=_cuerpo("No se pudo completar la revisión.", 500),
        )

    @app.get("/api/v1/salud", response_model=Salud)
    def salud() -> Salud:
        return Salud(estado="ok")

    @app.post("/api/v1/denuncias/guiada", response_model=ResultadoGuiado)
    def guiada(pedido: PedidoGuiado, request: Request) -> ResultadoGuiado:
        cfg_pedido = _ajustes(request)
        if not _secreto_valido(cfg_pedido, request):
            _log.warning("secreto_rechazado")
            raise StarletteHTTPException(status_code=401, detail="No autorizado.")
        try:
            bruto = getattr(request.app.state, "enviar_crm", None)
            enviador = cast(Enviador, bruto) if callable(bruto) else None
            return entregar(
                directorio_datos(cfg_pedido),
                pedido,
                crm_url=cfg_pedido.crm_url,
                enviar=enviador,
                dormir=time.sleep,
            )
        except FileNotFoundError:
            raise StarletteHTTPException(
                status_code=500,
                detail="No se pudo completar la revisión.",
            ) from None

    if not publicada:

        @app.post("/api/v1/denuncias/revisar", response_model=ResultadoRevision)
        def revisar(pedido: PedidoRevision, request: Request) -> ResultadoRevision:
            cfg_pedido = _ajustes(request)
            try:
                directorio = directorio_datos(cfg_pedido)
                if pedido.denuncia is not None:
                    return revisar_denuncia_recibida(directorio, pedido.denuncia)
                if pedido.id_denuncia is None:
                    raise StarletteHTTPException(
                        status_code=400, detail="Indica id_denuncia o denuncia."
                    )
                return revisar_por_id(directorio, pedido.id_denuncia)
            except DenunciaNoEncontrada as exc:
                raise StarletteHTTPException(
                    status_code=404,
                    detail=f"No existe la denuncia {exc.id_denuncia}.",
                ) from None
            except FileNotFoundError:
                raise StarletteHTTPException(
                    status_code=500,
                    detail="No se pudo completar la revisión.",
                ) from None

    return app


def _ajustes(request: Request) -> Ajustes:
    cfg_pedido = request.app.state.ajustes
    if not isinstance(cfg_pedido, Ajustes):
        raise StarletteHTTPException(status_code=500, detail="No se pudo completar la revisión.")
    return cfg_pedido


def _secreto_valido(cfg: Ajustes, request: Request) -> bool:
    # DEMO: el secreto llega en crudo, sin Bearer, en el encabezado
    # TOOL_SECRET_HEADER. Si esa variable no está, el nombre es
    # x-faro-tool-secret. Se compara en tiempo constante con TOOL_SECRET.
    # Para rehacerlo en vivo, cambia el nombre o el valor en Railway y en Faro.
    # No los escribas en este archivo.
    # ponytail: [rotar el secreto desde el panel sin redeploy si la plataforma lo permite]
    nombre = cfg.tool_secret_header.strip()
    esperado = cfg.tool_secret
    if not nombre or not esperado:
        return False
    recibido = request.headers.get(nombre, "")
    return hmac.compare_digest(_huella(recibido), _huella(esperado))


def _huella(valor: str) -> bytes:
    return hashlib.sha256(valor.encode("utf-8")).digest()


def _cuerpo(detalle: str, status_code: int) -> dict[str, str | int]:
    return {"detail": detalle, "status_code": status_code}


app = crear_app()
