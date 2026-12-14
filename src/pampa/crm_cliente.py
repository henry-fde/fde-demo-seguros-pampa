"""Cliente del CRM simulado. Solo un 2xx de este legajo queda registrado."""

import json
import re
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

from pampa.catalogo import cargar_campos_crm, cargar_reglas_crm
from pampa.config import Ajustes
from pampa.guiar import preparar_registro
from pampa.modelos import PedidoGuiado, RegistroCrm, ResultadoGuiado, registro_sin_intento
from pampa.registro import logger_pampa
from pampa.trazas import emitir

_log = logger_pampa("crm_cliente")
_PATRON_CRM = re.compile(r"^CRM-[A-Z0-9]{5}$")
# DEMO: tope de intentos. Se reintenta 429, 503, timeout y caída de conexión.
# Un 422 no se reintenta. No uses un while True: la demo se queda colgada.
_MAX_INTENTOS = 3
# DEMO: un Retry-After más largo que esto se recorta, para no frenar la clase.
_TOPE_ESPERA_S = 5.0
_TIMEOUT_HTTP = 2.0
_REINTENTABLES = frozenset({429, 503})
_EXITO = frozenset({200, 201, 409})


@dataclass(frozen=True)
class Politica:
    max_intentos: int = _MAX_INTENTOS
    espera_s: float = 0.2
    tope_espera_s: float = _TOPE_ESPERA_S


@dataclass(frozen=True)
class RespuestaHttp:
    status: int
    headers: dict[str, str]
    cuerpo: dict[str, Any]


class ErrorDeRed(Exception):
    def __init__(self, codigo: Literal["timeout", "conexion"]) -> None:
        super().__init__(codigo)
        self.codigo = codigo


Enviador = Callable[[dict[str, Any]], RespuestaHttp]
Dormir = Callable[[float], None]


@dataclass(frozen=True)
class _Aceptado:
    id_crm: str | None


def registrar_legajo(
    enviar: Enviador,
    cuerpo: dict[str, Any],
    documentados: set[str],
    politica: Politica,
    dormir: Dormir,
) -> RegistroCrm:
    # DEMO: solo un 2xx de este CLM_ID, o un 409 con el mismo legajo, queda registrado.
    # La versión ingenua da por registrado cualquier respuesta, también un 422.
    # Para rehacer el error en vivo, cambia la llamada de abajo por registrar_ingenuo.
    # ponytail: [sacar registrar_ingenuo cuando cierre la demo de esta sesión]
    return registrar_defensivo(enviar, cuerpo, documentados, politica, dormir)


def registrar_ingenuo(
    enviar: Enviador,
    cuerpo: dict[str, Any],
    documentados: set[str],
    politica: Politica,
    dormir: Dormir,
) -> RegistroCrm:
    """Da por registrado lo que el CRM haya respondido, aunque no lo haya guardado."""
    del documentados, politica, dormir
    try:
        enviar(cuerpo)
    except ErrorDeRed as exc:
        return _cerrar("no_registrado", 1, exc.codigo, True)
    _anotar("registrado", 1, None)
    return RegistroCrm(estado="registrado", intentos=1)


def registrar_defensivo(
    enviar: Enviador,
    cuerpo: dict[str, Any],
    documentados: set[str],
    politica: Politica,
    dormir: Dormir,
) -> RegistroCrm:
    clm = cuerpo.get("CLM_ID")
    clm_id = clm if isinstance(clm, str) else ""
    tope = politica.max_intentos if politica.max_intentos >= 1 else 1
    for numero in range(1, tope + 1):
        try:
            respuesta = enviar(cuerpo)
        except ErrorDeRed as exc:
            if numero == tope:
                return _cerrar("no_registrado", numero, exc.codigo, True)
            dormir(politica.espera_s)
            continue
        aceptado = _aceptado(respuesta, clm_id)
        if aceptado is not None:
            _anotar("registrado", numero, None)
            return RegistroCrm(estado="registrado", id_crm=aceptado.id_crm, intentos=numero)
        if respuesta.status in _EXITO:
            return _cerrar("no_registrado", numero, "respuesta_ajena", False)
        if respuesta.status in _REINTENTABLES and numero < tope:
            dormir(_pausa(respuesta, politica))
            continue
        if respuesta.status in _REINTENTABLES:
            codigo = "tope" if respuesta.status == 429 else "transitorio"
            return _cerrar("no_registrado", numero, codigo, True)
        return _negocio(respuesta, documentados, numero)
    return _cerrar("no_registrado", tope, "transitorio", True)


def entregar(
    directorio: Path,
    pedido: PedidoGuiado,
    *,
    crm_url: str,
    enviar: Enviador | None,
    dormir: Dormir,
    cfg: Ajustes | None = None,
) -> ResultadoGuiado:
    resultado, cuerpo = preparar_registro(directorio, pedido, cfg)
    if cuerpo is None or not crm_url:
        return resultado.model_copy(update={"registro": registro_sin_intento()})
    enviador = enviar if enviar is not None else (lambda carga: enviar_json(crm_url, carga))
    inicio = time.monotonic()
    registro = registrar_legajo(
        enviador,
        cuerpo,
        campos_documentados(directorio),
        politica_de(directorio),
        dormir,
    )
    if cfg is not None:
        emitir(
            cfg,
            "registro_crm",
            {
                "estado": registro.estado,
                "intentos": registro.intentos,
                "codigo": registro.codigo,
                "duracion_ms": int((time.monotonic() - inicio) * 1000),
            },
        )
    return resultado.model_copy(update={"registro": registro})


def politica_de(directorio: Path) -> Politica:
    reglas = cargar_reglas_crm(directorio / "crm_simulado.yaml")
    return Politica(espera_s=reglas.espera_demo_ms / 1000)


def campos_documentados(directorio: Path) -> set[str]:
    campos = cargar_campos_crm(directorio / "campos_crm.yaml")
    return {campo.nombre_interno for campo in campos.campos}


def enviar_json(
    url_base: str,
    cuerpo: dict[str, Any],
    timeout: float = _TIMEOUT_HTTP,
) -> RespuestaHttp:
    destino = _url_legajos(url_base)
    data = json.dumps(cuerpo).encode("utf-8")
    pedido = urllib.request.Request(
        destino,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as respuesta:
            bruto = respuesta.read()
            status = int(respuesta.status)
            headers = {clave.lower(): valor for clave, valor in respuesta.headers.items()}
    except urllib.error.HTTPError as exc:
        bruto = exc.read()
        status = exc.code
        headers = {clave.lower(): valor for clave, valor in exc.headers.items()}
    except TimeoutError as exc:
        raise ErrorDeRed("timeout") from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise ErrorDeRed("timeout") from exc
        raise ErrorDeRed("conexion") from exc
    except OSError as exc:
        raise ErrorDeRed("conexion") from exc
    return RespuestaHttp(status, headers, _objeto(bruto))


def _url_legajos(url_base: str) -> str:
    partes = urlparse(url_base)
    if partes.scheme not in {"http", "https"} or partes.hostname is None:
        raise ErrorDeRed("conexion")
    if partes.username is not None or partes.password is not None:
        raise ErrorDeRed("conexion")
    return url_base.rstrip("/") + "/api/v1/legajos"


def _objeto(bruto: bytes) -> dict[str, Any]:
    try:
        carga = json.loads(bruto.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return {}
    if isinstance(carga, dict):
        return {str(clave): valor for clave, valor in carga.items()}
    return {}


def _aceptado(respuesta: RespuestaHttp, clm_id: str) -> _Aceptado | None:
    if respuesta.status not in _EXITO or not clm_id:
        return None
    legajo = respuesta.cuerpo.get("legajo")
    if not isinstance(legajo, dict) or legajo.get("CLM_ID") != clm_id:
        return None
    estado = respuesta.cuerpo.get("estado")
    if respuesta.status == 201 or respuesta.status == 409 or estado in {"ya_existe", "registrado"}:
        return _Aceptado(_id_crm(respuesta.cuerpo.get("id_crm")))
    return None


def _id_crm(valor: object) -> str | None:
    if isinstance(valor, str) and _PATRON_CRM.fullmatch(valor):
        return valor
    return None


def _pausa(respuesta: RespuestaHttp, politica: Politica) -> float:
    if respuesta.status != 429:
        return politica.espera_s
    indicado = _retry_after(respuesta.headers)
    if indicado is None:
        return politica.espera_s
    return min(indicado, politica.tope_espera_s)


def _retry_after(headers: dict[str, str]) -> float | None:
    bruto = headers.get("retry-after", "").strip()
    if not bruto:
        return None
    try:
        valor = float(bruto)
    except ValueError:
        return None
    if valor < 0:
        return None
    return valor


def _negocio(respuesta: RespuestaHttp, documentados: set[str], intentos: int) -> RegistroCrm:
    codigo = respuesta.cuerpo.get("codigo")
    if not isinstance(codigo, str) or not codigo:
        codigo = "crm"
    crudos = respuesta.cuerpo.get("campos")
    nombres = [item for item in crudos if isinstance(item, str)] if isinstance(crudos, list) else []
    fuera = (
        [item for item in nombres if item not in documentados]
        if codigo == "campos_obligatorios"
        else []
    )
    return _cerrar("no_registrado", intentos, codigo, False, nombres, fuera)


def _cerrar(
    estado: Literal["registrado", "no_registrado"],
    intentos: int,
    codigo: str | None,
    reintentable: bool,
    campos: list[str] | None = None,
    fuera: list[str] | None = None,
) -> RegistroCrm:
    _anotar(estado, intentos, codigo)
    return RegistroCrm(
        estado=estado,
        intentos=intentos,
        reintentable=reintentable,
        codigo=codigo,
        campos_faltantes=campos or [],
        fuera_de_contrato=fuera or [],
    )


def _anotar(estado: str, intentos: int, codigo: str | None) -> None:
    _log.info(
        "registro_crm",
        extra={"contexto": {"estado": estado, "intentos": intentos, "codigo": codigo}},
    )
