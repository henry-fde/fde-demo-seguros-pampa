"""Endpoint local de pre-validación. HO2 lo despliega y le conecta la tool."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from pampa.config import Ajustes
from pampa.middlewares import CabecerasDeSeguridad, IdentificadorDePedido, LimiteDeTasa
from pampa.modelos import PedidoRevision, ResultadoRevision
from pampa.registro import configurar_registro, logger_pampa
from pampa.rutas import directorio_datos
from pampa.servicio import DenunciaNoEncontrada, revisar_denuncia_recibida, revisar_por_id

_log = logger_pampa("api")


def crear_app(ajustes: Ajustes | None = None) -> FastAPI:
    cfg = ajustes if ajustes is not None else Ajustes()
    configurar_registro(cfg.nivel_log)
    app = FastAPI(
        title="Pre-validación de denuncias",
        version="0.1.0",
        description=(
            "Pre-valida el legajo de una denuncia de auto. "
            "No decide la cobertura: deja el caso para una persona."
        ),
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
    )
    app.state.ajustes = cfg
    # El último middleware agregado queda afuera.
    app.add_middleware(LimiteDeTasa, limite=cfg.limite_por_minuto)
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
    async def error_validacion(_pedido: Request, _exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=_cuerpo("El cuerpo no cumple el esquema de revisión.", 422),
        )

    @app.exception_handler(Exception)
    async def error_no_controlado(_pedido: Request, exc: Exception) -> JSONResponse:
        _log.error("error_no_controlado", extra={"contexto": {"tipo": type(exc).__name__}})
        return JSONResponse(
            status_code=500,
            content=_cuerpo("No se pudo completar la revisión.", 500),
        )

    @app.post("/api/v1/denuncias/revisar", response_model=ResultadoRevision)
    def revisar(pedido: PedidoRevision, request: Request) -> ResultadoRevision:
        # DEMO: este endpoint no exige secreto en HO1. En HO2 se compara una
        # clave leída del entorno, nunca escrita en el código. Para rehacerlo
        # en vivo, señala este lugar y deja el secreto para esa sesión.
        # ponytail: [dependencia de API key en header antes de publicar el servicio]
        cfg_pedido = request.app.state.ajustes
        if not isinstance(cfg_pedido, Ajustes):
            raise StarletteHTTPException(
                status_code=500, detail="No se pudo completar la revisión."
            )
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


def _cuerpo(detalle: str, status_code: int) -> dict[str, str | int]:
    return {"detail": detalle, "status_code": status_code}


app = crear_app()
