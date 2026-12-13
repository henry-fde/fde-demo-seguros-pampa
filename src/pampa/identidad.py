"""Secreto de la tool y token del liquidador. Una credencial no reemplaza a la otra."""

import hashlib
import hmac
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Self
from urllib.parse import urlparse

import yaml

from pampa.catalogo import cargar_secretos_tool
from pampa.config import Ajustes
from pampa.modelos import LegajoConsultado
from pampa.registro import logger_pampa

_log = logger_pampa("identidad")
_ROL = "liquidador"
_TIMEOUT_S = 2.0
_TOPE_TOKEN = 8192
Modo = Literal["tool", "legajo"]
Motivo = Literal[
    "ok",
    "secreto_invalido",
    "sin_token",
    "sin_configuracion",
    "token_inactivo",
    "issuer_ajeno",
    "cliente_ajeno",
    "sin_rol",
    "identidad_no_disponible",
]


class ErrorDeIdentidad(Exception):
    """Keycloak no respondió. El legajo no se abre."""


@dataclass(frozen=True)
class FichaToken:
    activo: bool
    issuer: str
    cliente: str
    audiencia: tuple[str, ...]
    roles: tuple[str, ...]

    @classmethod
    def inactiva(cls) -> Self:
        return cls(False, "", "", (), ())


@dataclass(frozen=True)
class PedidoAcceso:
    secreto: str
    token: str
    modo: Modo


@dataclass(frozen=True)
class Decision:
    status: int
    detalle: str
    motivo: Motivo


@dataclass
class MemoriaIngenua:
    """La credencial que ya pasó. La versión ingenua no la suelta."""

    secretos: list[str] | None = None
    tokens: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class LecturaCrm:
    status: int
    id_crm: str | None = None
    legajo: dict[str, Any] | None = None


Consultor = Callable[[str], FichaToken]
LectorLegajo = Callable[[str], LecturaCrm]


@dataclass(frozen=True)
class Fuentes:
    cfg: Ajustes
    directorio: Path | None
    consultar: Consultor
    memoria: MemoriaIngenua


def autorizar(pedido: PedidoAcceso, fuentes: Fuentes) -> Decision:
    # DEMO: cada llamada relee los secretos activos y vuelve a preguntar a Keycloak
    # si el token sigue vigente. La versión ingenua se queda con la primera
    # credencial que vio y la sigue aceptando después de revocarla.
    # Para rehacer el error en vivo, cambia la llamada de abajo por autorizar_ingenuo.
    # ponytail: [sacar autorizar_ingenuo cuando cierre la demo de esta sesión]
    return autorizar_defensivo(pedido, fuentes)


def autorizar_ingenuo(pedido: PedidoAcceso, fuentes: Fuentes) -> Decision:
    """Acepta de nuevo la credencial que ya entró, aunque ya no esté vigente."""
    memoria = fuentes.memoria
    if memoria.secretos is None:
        memoria.secretos = secretos_vigentes(fuentes.cfg, fuentes.directorio)
    if pedido.modo == "tool":
        if coincide(pedido.secreto, memoria.secretos):
            return _ok()
        return _no(401, "No autorizado.", "secreto_invalido")
    if not pedido.token:
        return _no(401, "No autorizado.", "sin_token")
    if pedido.token in memoria.tokens:
        return _ok()
    decision = _token(pedido.token, fuentes)
    if decision.status == 200:
        memoria.tokens.add(pedido.token)
    return decision


def autorizar_defensivo(pedido: PedidoAcceso, fuentes: Fuentes) -> Decision:
    if pedido.modo == "tool":
        vigentes = secretos_vigentes(fuentes.cfg, fuentes.directorio)
        if coincide(pedido.secreto, vigentes):
            return _ok()
        return _no(401, "No autorizado.", "secreto_invalido")
    return _token(pedido.token, fuentes)


def secretos_vigentes(cfg: Ajustes, directorio: Path | None) -> list[str]:
    """El entorno puede traer viejo y nuevo, separados por coma. El YAML es solo local."""
    # ponytail: [otra separación si el secreto publicado necesita llevar una coma]
    lista = _partir(cfg.tool_secret)
    if cfg.entorno == "local" and directorio is not None:
        lista.extend(_del_archivo(directorio / "secretos_tool.yaml"))
    return lista


def coincide(recibido: str, activos: list[str]) -> bool:
    if not recibido or not activos:
        return False
    huella = _huella(recibido)
    ok = False
    for esperado in activos:
        if esperado:
            ok = hmac.compare_digest(huella, _huella(esperado)) or ok
    return ok


def token_de_autorizacion(valor: str) -> str:
    esquema, separador, token = valor.strip().partition(" ")
    if esquema.lower() != "bearer" or not separador:
        return ""
    limpio = token.strip()
    if not limpio or len(limpio) > _TOPE_TOKEN:
        return ""
    return limpio


def ficha_de(cuerpo: dict[str, Any]) -> FichaToken:
    if cuerpo.get("active") is not True:
        return FichaToken.inactiva()
    issuer = cuerpo.get("iss")
    cliente = cuerpo.get("azp")
    return FichaToken(
        True,
        issuer if isinstance(issuer, str) else "",
        cliente if isinstance(cliente, str) else "",
        _audiencia(cuerpo.get("aud")),
        _roles(cuerpo.get("realm_access")),
    )


def consultar_keycloak(cfg: Ajustes, token: str, timeout: float = _TIMEOUT_S) -> FichaToken:
    destino = _url_introspeccion(cfg.oidc_issuer)
    if destino is None or not cfg.oidc_client_id or not cfg.oidc_client_secret or not token:
        raise ErrorDeIdentidad
    data = urllib.parse.urlencode(
        {
            "token": token,
            "client_id": cfg.oidc_client_id,
            "client_secret": cfg.oidc_client_secret,
        }
    ).encode("utf-8")
    pedido = urllib.request.Request(
        destino,
        data=data,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as respuesta:
            bruto = respuesta.read()
            status = int(respuesta.status)
    except urllib.error.HTTPError as exc:
        exc.read()
        raise ErrorDeIdentidad from None
    except (TimeoutError, urllib.error.URLError, OSError):
        raise ErrorDeIdentidad from None
    if status != 200:
        raise ErrorDeIdentidad
    return ficha_de(_objeto(bruto))


def leer_legajo_crm(url_base: str, clm_id: str, timeout: float = _TIMEOUT_S) -> LecturaCrm:
    destino = _url_legajo(url_base, clm_id)
    if destino is None:
        return LecturaCrm(503)
    pedido = urllib.request.Request(destino, headers={"Accept": "application/json"}, method="GET")
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as respuesta:
            bruto = respuesta.read()
            status = int(respuesta.status)
    except urllib.error.HTTPError as exc:
        exc.read()
        if exc.code == 404:
            return LecturaCrm(404)
        return LecturaCrm(503)
    except (TimeoutError, urllib.error.URLError, OSError):
        return LecturaCrm(503)
    if status != 200:
        return LecturaCrm(503)
    return _lectura(clm_id, _objeto(bruto))


def legajo_consultado(lectura: LecturaCrm) -> LegajoConsultado | None:
    if lectura.status != 200 or lectura.id_crm is None or lectura.legajo is None:
        return None
    try:
        return LegajoConsultado.model_validate({"id_crm": lectura.id_crm, "legajo": lectura.legajo})
    except ValueError:
        return None


def _token(token: str, fuentes: Fuentes) -> Decision:
    cfg = fuentes.cfg
    if not token:
        return _no(401, "No autorizado.", "sin_token")
    if not cfg.oidc_issuer or not cfg.oidc_client_id or not cfg.oidc_client_secret:
        return _no(401, "No autorizado.", "sin_configuracion")
    try:
        ficha = fuentes.consultar(token)
    except ErrorDeIdentidad:
        _log.warning("identidad_no_disponible")
        return _no(401, "No autorizado.", "identidad_no_disponible")
    if not ficha.activo:
        return _no(401, "No autorizado.", "token_inactivo")
    if _normalizar(ficha.issuer) != _normalizar(cfg.oidc_issuer):
        return _no(401, "No autorizado.", "issuer_ajeno")
    if ficha.cliente != cfg.oidc_client_id and cfg.oidc_client_id not in ficha.audiencia:
        return _no(403, "No tienes permiso para ver este legajo.", "cliente_ajeno")
    if _ROL not in ficha.roles:
        return _no(403, "No tienes permiso para ver este legajo.", "sin_rol")
    return _ok()


def _partir(crudo: str) -> list[str]:
    return [parte.strip() for parte in crudo.split(",") if parte.strip()]


def _del_archivo(ruta: Path) -> list[str]:
    if not ruta.is_file():
        return []
    try:
        return cargar_secretos_tool(ruta)
    except (OSError, ValueError, yaml.YAMLError):
        _log.warning("secretos_invalidos")
        return []


def _huella(valor: str) -> bytes:
    return hashlib.sha256(valor.encode("utf-8")).digest()


def _ok() -> Decision:
    return Decision(200, "", "ok")


def _no(status: int, detalle: str, motivo: Motivo) -> Decision:
    return Decision(status, detalle, motivo)


def _audiencia(valor: object) -> tuple[str, ...]:
    if isinstance(valor, str):
        return (valor,)
    if isinstance(valor, list):
        return tuple(item for item in valor if isinstance(item, str))
    return ()


def _roles(valor: object) -> tuple[str, ...]:
    if not isinstance(valor, dict):
        return ()
    crudos = valor.get("roles")
    if not isinstance(crudos, list):
        return ()
    return tuple(item for item in crudos if isinstance(item, str))


def _normalizar(url: str) -> str:
    return url.strip().rstrip("/")


def _objeto(bruto: bytes) -> dict[str, Any]:
    try:
        carga = json.loads(bruto.decode("utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return {}
    if isinstance(carga, dict):
        return {str(clave): valor for clave, valor in carga.items()}
    return {}


def _lectura(clm_id: str, cuerpo: dict[str, Any]) -> LecturaCrm:
    legajo = cuerpo.get("legajo")
    id_crm = cuerpo.get("id_crm")
    if not isinstance(legajo, dict) or not isinstance(id_crm, str):
        return LecturaCrm(503)
    if legajo.get("CLM_ID") not in {None, clm_id}:
        return LecturaCrm(503)
    return LecturaCrm(200, id_crm, legajo)


def _url_introspeccion(issuer: str) -> str | None:
    if _url_publica(issuer) is None:
        return None
    return issuer.rstrip("/") + "/protocol/openid-connect/token/introspect"


def _url_legajo(url_base: str, clm_id: str) -> str | None:
    if _url_publica(url_base) is None:
        return None
    return url_base.rstrip("/") + "/api/v1/legajos/" + urllib.parse.quote(clm_id, safe="")


def _url_publica(url: str) -> str | None:
    if not url:
        return None
    partes = urlparse(url)
    if partes.scheme not in {"http", "https"} or partes.hostname is None:
        return None
    if partes.username is not None or partes.password is not None:
        return None
    return url
