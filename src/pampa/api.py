"""API de pre-validación. En producción quedan la tool, la salud y el legajo del liquidador."""

import re
import time
from typing import cast

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from starlette.exceptions import HTTPException as StarletteHTTPException

from pampa.config import Ajustes
from pampa.crm_cliente import Enviador, entregar
from pampa.fotos import (
    AlmacenFotos,
    FotoAusente,
    FotoInvalida,
    almacen_de,
    enlace,
    firma_vigente,
    guardar,
    leer,
    leer_publico,
    motivo_firma,
    tope_bytes,
)
from pampa.identidad import (
    Consultor,
    Fuentes,
    LectorLegajo,
    MemoriaIngenua,
    PedidoAcceso,
    autorizar,
    consultar_keycloak,
    leer_legajo_crm,
    legajo_consultado,
    token_de_autorizacion,
)
from pampa.middlewares import CabecerasDeSeguridad, IdentificadorDePedido, LimiteDeTasa
from pampa.modelos import (
    PATRON_DENUNCIA,
    LegajoConsultado,
    PedidoGuiado,
    PedidoRevision,
    ResultadoGuiado,
    ResultadoRevision,
    Salud,
)
from pampa.registro import configurar_registro, logger_pampa
from pampa.rutas import directorio_datos
from pampa.servicio import DenunciaNoEncontrada, revisar_denuncia_recibida, revisar_por_id
from pampa.trazas import emitir

_log = logger_pampa("api")
_PATRON_DENUNCIA = re.compile(PATRON_DENUNCIA)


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
            allow_methods=["POST", "GET", "PUT", "OPTIONS"],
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
        inicio = time.monotonic()
        if not _secreto_valido(cfg_pedido, request):
            _log.warning("secreto_rechazado")
            emitir(cfg_pedido, "secreto_rechazado", {"ruta": "/api/v1/denuncias/guiada"})
            raise StarletteHTTPException(status_code=401, detail="No autorizado.")
        try:
            bruto = getattr(request.app.state, "enviar_crm", None)
            enviador = cast(Enviador, bruto) if callable(bruto) else None
            directorio = directorio_datos(cfg_pedido)
            resultado = entregar(
                directorio,
                pedido,
                crm_url=cfg_pedido.crm_url,
                enviar=enviador,
                dormir=time.sleep,
                cfg=cfg_pedido,
            )
            emitir(
                cfg_pedido,
                "denuncia_guiada",
                {
                    "estado": resultado.estado,
                    "relato": pedido.relato,
                    "poliza_o_patente": pedido.poliza_o_patente,
                    "tercero": pedido.tercero,
                },
            )
            emitir(
                cfg_pedido,
                "latencia_pedido",
                {
                    "ruta": "/api/v1/denuncias/guiada",
                    "duracion_ms": int((time.monotonic() - inicio) * 1000),
                },
            )
            return resultado
        except FileNotFoundError:
            raise StarletteHTTPException(
                status_code=500,
                detail="No se pudo completar la revisión.",
            ) from None

    @app.get("/api/v1/legajos/{clm_id}", response_model=LegajoConsultado)
    def ver_legajo(clm_id: str, request: Request) -> LegajoConsultado:
        """Devuelve el legajo a un liquidador. No decide la cobertura."""
        # ponytail: [asignar cada legajo a un liquidador cuando exista esa relación]
        cfg_pedido = _ajustes(request)
        decision = autorizar(_acceso_legajo(request), _fuentes(request, cfg_pedido))
        if decision.status != 200:
            _log.warning(
                "identidad_rechazada",
                extra={"contexto": {"motivo": decision.motivo}},
            )
            emitir(
                cfg_pedido,
                "identidad_rechazada",
                {"motivo": decision.motivo, "status": decision.status},
            )
            raise StarletteHTTPException(status_code=decision.status, detail=decision.detalle)
        if _PATRON_DENUNCIA.fullmatch(clm_id) is None:
            raise StarletteHTTPException(status_code=404, detail="No existe el legajo.")
        lectura = _lector(request, cfg_pedido)(clm_id)
        if lectura.status == 404:
            raise StarletteHTTPException(status_code=404, detail="No existe el legajo.")
        consultado = legajo_consultado(lectura)
        if consultado is None:
            _log.warning("legajo_no_consultado")
            raise StarletteHTTPException(
                status_code=503,
                detail="No se pudo consultar el legajo.",
            )
        _log.info("legajo_consultado", extra={"contexto": {"id": clm_id}})
        return consultado

    @app.put("/api/v1/fotos/{foto_id}")
    async def subir_foto(
        foto_id: str,
        request: Request,
        uso: str = Query(default=""),
        exp: str = Query(default=""),
        sig: str = Query(default=""),
    ) -> JSONResponse:
        cfg_pedido = _ajustes(request)
        almacen = _almacen_fotos(request, cfg_pedido)
        if uso != "subir" or not firma_vigente(almacen, foto_id, "subir", exp, sig):
            emitir(
                cfg_pedido,
                "foto_enlace_rechazado",
                {
                    "uso": uso or "subir",
                    "motivo": motivo_firma(almacen, foto_id, uso or "subir", exp, sig),
                },
            )
            raise StarletteHTTPException(status_code=401, detail="No autorizado.")
        bruto = await request.body()
        if len(bruto) > tope_bytes():
            raise StarletteHTTPException(status_code=413, detail="El archivo supera el tope.")
        try:
            publica = guardar(almacen, foto_id, bruto)
        except FotoInvalida:
            raise StarletteHTTPException(
                status_code=400,
                detail="No se pudo guardar la foto.",
            ) from None
        cuerpo: dict[str, str] = {"id": foto_id, "estado": "cargado"}
        if publica:
            cuerpo["enlace_publico"] = publica
        return JSONResponse(cuerpo)

    @app.get("/api/v1/fotos/{foto_id}")
    def ver_foto(
        foto_id: str,
        request: Request,
        uso: str = Query(default=""),
        exp: str = Query(default=""),
        sig: str = Query(default=""),
    ) -> Response:
        cfg_pedido = _ajustes(request)
        almacen = _almacen_fotos(request, cfg_pedido)
        if uso or exp or sig:
            if uso == "ver" and firma_vigente(almacen, foto_id, "ver", exp, sig):
                pass
            else:
                emitir(
                    cfg_pedido,
                    "foto_enlace_rechazado",
                    {
                        "uso": uso or "ver",
                        "motivo": motivo_firma(almacen, foto_id, uso or "ver", exp, sig),
                    },
                )
                raise StarletteHTTPException(status_code=401, detail="No autorizado.")
        else:
            decision = autorizar(_acceso_legajo(request), _fuentes(request, cfg_pedido))
            if decision.status != 200:
                emitir(
                    cfg_pedido,
                    "identidad_rechazada",
                    {"motivo": decision.motivo, "status": decision.status},
                )
                raise StarletteHTTPException(status_code=decision.status, detail=decision.detalle)
        try:
            bruto = leer(almacen, foto_id)
        except (FotoInvalida, FotoAusente):
            raise StarletteHTTPException(status_code=404, detail="No existe la foto.") from None
        return Response(content=bruto, media_type="application/octet-stream")

    @app.post("/api/v1/fotos/{foto_id}/enlace")
    def enlace_ver(foto_id: str, request: Request) -> JSONResponse:
        cfg_pedido = _ajustes(request)
        decision = autorizar(_acceso_legajo(request), _fuentes(request, cfg_pedido))
        if decision.status != 200:
            emitir(
                cfg_pedido,
                "identidad_rechazada",
                {"motivo": decision.motivo, "status": decision.status},
            )
            raise StarletteHTTPException(status_code=decision.status, detail=decision.detalle)
        almacen = _almacen_fotos(request, cfg_pedido)
        try:
            url = enlace(almacen, foto_id, "ver")
        except FotoInvalida:
            raise StarletteHTTPException(status_code=401, detail="No autorizado.") from None
        return JSONResponse({"enlace": url})

    @app.get("/api/v1/publico/fotos/{foto_id}")
    def ver_foto_publica(foto_id: str, request: Request) -> Response:
        cfg_pedido = _ajustes(request)
        almacen = _almacen_fotos(request, cfg_pedido)
        try:
            bruto = leer_publico(almacen, foto_id)
        except (FotoInvalida, FotoAusente):
            raise StarletteHTTPException(status_code=404, detail="No existe la foto.") from None
        return Response(content=bruto, media_type="application/octet-stream")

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
    # DEMO: el secreto de la tool llega en crudo, sin Bearer. No es el client
    # secret de Keycloak. La rotación en vivo está en autorizar.
    decision = autorizar(_acceso_tool(cfg, request), _fuentes(request, cfg))
    return decision.status == 200


def _acceso_tool(cfg: Ajustes, request: Request) -> PedidoAcceso:
    nombre = cfg.tool_secret_header.strip()
    secreto = request.headers.get(nombre, "") if nombre else ""
    return PedidoAcceso(secreto=secreto, token="", modo="tool")


def _acceso_legajo(request: Request) -> PedidoAcceso:
    return PedidoAcceso(
        secreto="",
        token=token_de_autorizacion(request.headers.get("authorization", "")),
        modo="legajo",
    )


def _fuentes(request: Request, cfg: Ajustes) -> Fuentes:
    try:
        directorio = directorio_datos(cfg)
    except FileNotFoundError:
        directorio = None
    return Fuentes(cfg, directorio, _consultor(request, cfg), _memoria(request))


def _consultor(request: Request, cfg: Ajustes) -> Consultor:
    bruto = getattr(request.app.state, "consultar_token", None)
    if callable(bruto):
        return cast(Consultor, bruto)
    return lambda token: consultar_keycloak(cfg, token)


def _lector(request: Request, cfg: Ajustes) -> LectorLegajo:
    bruto = getattr(request.app.state, "leer_legajo", None)
    if callable(bruto):
        return cast(LectorLegajo, bruto)
    return lambda clm_id: leer_legajo_crm(cfg.crm_url, clm_id)


def _memoria(request: Request) -> MemoriaIngenua:
    memoria = getattr(request.app.state, "memoria_ingenua", None)
    if not isinstance(memoria, MemoriaIngenua):
        memoria = MemoriaIngenua()
        request.app.state.memoria_ingenua = memoria
    return memoria


def _almacen_fotos(request: Request, cfg: Ajustes) -> AlmacenFotos:
    try:
        directorio = directorio_datos(cfg)
    except FileNotFoundError:
        raise StarletteHTTPException(
            status_code=500,
            detail="No se pudo completar la revisión.",
        ) from None
    return almacen_de(cfg, directorio)


def _cuerpo(detalle: str, status_code: int) -> dict[str, str | int]:
    return {"detail": detalle, "status_code": status_code}


app = crear_app()
