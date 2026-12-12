"""CRM simulado del partner. Memoria del proceso, tope y campos exigidos."""

import json
import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

from fastapi import Body, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from pampa.catalogo import cargar_campos_crm, cargar_reglas_crm
from pampa.middlewares import CabecerasDeSeguridad, IdentificadorDePedido
from pampa.modelos import ReglasCrm
from pampa.registro import configurar_registro, logger_pampa
from pampa.rutas import directorio_datos

_log = logger_pampa("crm")
_ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
_PATRON_DENUNCIA = re.compile(r"^DEN-[A-Z0-9]{5}$")
_PATRON_REF = re.compile(r"^FOTO-[A-Z0-9]{5}$")


@dataclass
class Guardado:
    id_crm: str
    legajo: dict[str, Any]


@dataclass
class MemoriaCrm:
    pedidos: int = 0
    fallos: dict[str, int] = field(default_factory=dict)
    legajos: dict[str, Guardado] = field(default_factory=dict)

    def cantidad(self) -> int:
        return len(self.legajos)


def crear_crm(directorio: Path | None = None) -> FastAPI:
    # ponytail: [publicar este proceso como segundo servicio cuando M3 conecte el agente]
    configurar_registro("INFO")
    app = FastAPI(
        title="CRM simulado de siniestros",
        version="0.1.0",
        description="Sustituto local del CRM del partner. No decide la cobertura.",
        docs_url=None,
        redoc_url=None,
        openapi_url="/openapi.json",
    )
    app.state.memoria = MemoriaCrm()
    app.state.directorio = directorio
    app.add_middleware(IdentificadorDePedido)
    app.add_middleware(CabecerasDeSeguridad, entorno="local")

    @app.exception_handler(StarletteHTTPException)
    async def error_http(_pedido: Request, exc: StarletteHTTPException) -> JSONResponse:
        detalle = (
            exc.detail if isinstance(exc.detail, str) else "No se pudo completar la solicitud."
        )
        return _error(exc.status_code, detalle)

    @app.exception_handler(RequestValidationError)
    async def error_validacion(_pedido: Request, _exc: RequestValidationError) -> JSONResponse:
        return _error(422, "El cuerpo no es un legajo.", "crm")

    @app.exception_handler(Exception)
    async def error_no_controlado(_pedido: Request, exc: Exception) -> JSONResponse:
        _log.error("error_no_controlado", extra={"contexto": {"tipo": type(exc).__name__}})
        return _error(500, "No se pudo completar el registro.")

    @app.get("/api/v1/salud")
    def salud() -> dict[str, str]:
        return {"estado": "ok"}

    @app.get("/api/v1/legajos/{clm_id}")
    def obtener(clm_id: str) -> JSONResponse:
        memoria = _memoria(app)
        if _PATRON_DENUNCIA.fullmatch(clm_id) is None or clm_id not in memoria.legajos:
            return _error(404, "No existe el legajo.")
        guardado = memoria.legajos[clm_id]
        return JSONResponse(
            status_code=200,
            content={"id_crm": guardado.id_crm, "legajo": guardado.legajo},
        )

    @app.post("/api/v1/legajos")
    def crear(cuerpo: Annotated[dict[str, Any], Body()]) -> JSONResponse:
        try:
            reglas, obligatorios = _reglas(app)
        except (OSError, ValueError):
            _log.error("reglas_invalidas")
            return _error(500, "No se pudo completar el registro.")
        return _recibir(_memoria(app), reglas, obligatorios, cuerpo)

    return app


def _recibir(
    memoria: MemoriaCrm,
    reglas: ReglasCrm,
    obligatorios: list[str],
    cuerpo: dict[str, Any],
) -> JSONResponse:
    memoria.pedidos += 1
    if memoria.pedidos > reglas.tope_pedidos:
        _log.info("crm_respondio", extra={"contexto": {"status": 429, "codigo": "tope"}})
        return _error(
            429,
            "Demasiadas solicitudes.",
            "tope",
            headers={"Retry-After": str(reglas.reintento_despues_s)},
        )
    clm = cuerpo.get("CLM_ID")
    if isinstance(clm, str) and clm in memoria.legajos:
        guardado = memoria.legajos[clm]
        _log.info("crm_respondio", extra={"contexto": {"status": 200, "codigo": "ya_existe"}})
        return JSONResponse(
            status_code=200,
            content={
                "estado": "ya_existe",
                "id_crm": guardado.id_crm,
                "legajo": guardado.legajo,
            },
        )
    faltan = _faltan(cuerpo, obligatorios, reglas.exigir_ademas)
    if faltan:
        return _error(422, "Faltan campos obligatorios.", "campos_obligatorios", faltan)
    documentos = _documentos_invalidos(cuerpo.get("DOC_ADJ"))
    if documentos is not None:
        return _error(422, "La referencia del documento no sirve.", documentos[0], documentos[1])
    clave = clm if isinstance(clm, str) else ""
    vistos = memoria.fallos.get(clave, 0)
    if vistos < reglas.fallos_antes_de_aceptar:
        memoria.fallos[clave] = vistos + 1
        _log.info("crm_respondio", extra={"contexto": {"status": 503, "codigo": "transitorio"}})
        return _error(503, "El CRM no está disponible.", "transitorio")
    copia = _copiar(cuerpo)
    if copia is None or not isinstance(clm, str):
        return _error(422, "Faltan campos obligatorios.", "campos_obligatorios", ["CLM_ID"])
    guardado = Guardado(id_crm=_nuevo_id(), legajo=copia)
    memoria.legajos[clm] = guardado
    _log.info("crm_respondio", extra={"contexto": {"status": 201, "codigo": "registrado"}})
    return JSONResponse(
        status_code=201,
        content={"estado": "registrado", "id_crm": guardado.id_crm, "legajo": guardado.legajo},
    )


def _faltan(cuerpo: dict[str, Any], obligatorios: list[str], extra: list[str]) -> list[str]:
    faltan: list[str] = []
    for nombre in [*obligatorios, *extra]:
        if nombre in faltan:
            continue
        if nombre not in cuerpo or not _presente(cuerpo[nombre]):
            faltan.append(nombre)
    return faltan


def _presente(valor: object) -> bool:
    if isinstance(valor, str):
        return bool(valor.strip())
    return valor is not None


def _documentos_invalidos(valor: object) -> tuple[str, list[str]] | None:
    if not isinstance(valor, list):
        return ("documento_invalido", ["DOC_ADJ"])
    for item in valor:
        if not isinstance(item, dict):
            return ("documento_invalido", ["DOC_ADJ"])
        carga = item.get("carga")
        referencia = item.get("referencia")
        if carga == "pendiente_de_carga":
            if referencia not in (None, ""):
                return ("referencia_invalida", ["referencia"])
            continue
        if carga == "cargado":
            if not isinstance(referencia, str) or _PATRON_REF.fullmatch(referencia) is None:
                return ("referencia_invalida", ["referencia"])
            continue
        return ("documento_invalido", ["DOC_ADJ"])
    return None


def _copiar(cuerpo: dict[str, Any]) -> dict[str, Any] | None:
    try:
        copia = json.loads(json.dumps(cuerpo))
    except (TypeError, ValueError):
        return None
    if isinstance(copia, dict):
        return {str(clave): valor for clave, valor in copia.items()}
    return None


def _nuevo_id() -> str:
    cuerpo = "".join(secrets.choice(_ALFABETO) for _ in range(5))
    return f"CRM-{cuerpo}"


def _reglas(app: FastAPI) -> tuple[ReglasCrm, list[str]]:
    directorio = _directorio(app)
    reglas = cargar_reglas_crm(directorio / "crm_simulado.yaml")
    campos = cargar_campos_crm(directorio / "campos_crm.yaml")
    obligatorios = [campo.nombre_interno for campo in campos.campos if campo.obligatorio]
    return reglas, obligatorios


def _directorio(app: FastAPI) -> Path:
    fijo = app.state.directorio
    if isinstance(fijo, Path):
        return fijo
    return directorio_datos()


def _memoria(app: FastAPI) -> MemoriaCrm:
    memoria = app.state.memoria
    if not isinstance(memoria, MemoriaCrm):
        raise RuntimeError("memoria")
    return memoria


def _error(
    status: int,
    detalle: str,
    codigo: str | None = None,
    campos: list[str] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    contenido: dict[str, Any] = {"detail": detalle, "status_code": status}
    if codigo is not None:
        contenido["codigo"] = codigo
    if campos is not None:
        contenido["campos"] = campos
    return JSONResponse(status_code=status, content=contenido, headers=headers)


app = crear_crm()
