"""Fotos en el almacén de Seguros Pampa. El CRM solo ve FOTO-XXXXX."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Literal
from urllib.parse import urlencode

from pampa.config import Ajustes
from pampa.registro import logger_pampa

_log = logger_pampa("fotos")
_ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
PATRON_FOTO = re.compile(r"^FOTO-[A-Z0-9]{5}$")
_TTL_S = 300
_TOPE_BYTES = 512 * 1024
Uso = Literal["subir", "ver"]


class FotoInvalida(Exception):
    """El identificador o la firma no sirven."""


class FotoAusente(Exception):
    """No hay bytes para esa referencia."""


@dataclass(frozen=True)
class AlmacenFotos:
    raiz: Path
    clave: str
    api_publica: str
    ttl_s: int = _TTL_S


def almacen_de(cfg: Ajustes, directorio: Path) -> AlmacenFotos:
    raiz = Path(cfg.foto_dir) if cfg.foto_dir else directorio / "fotos"
    return AlmacenFotos(
        raiz=raiz,
        clave=cfg.foto_firma,
        api_publica=cfg.api_publica.rstrip("/"),
    )


def reservar(almacen: AlmacenFotos) -> str:
    almacen.raiz.mkdir(parents=True, exist_ok=True)
    for _ in range(8):
        foto_id = "FOTO-" + "".join(secrets.choice(_ALFABETO) for _ in range(5))
        marca = _reserva(almacen, foto_id)
        try:
            marca.touch(exist_ok=False)
        except FileExistsError:
            continue
        return foto_id
    raise FotoInvalida


def enlace(almacen: AlmacenFotos, foto_id: str, uso: Uso) -> str:
    if PATRON_FOTO.fullmatch(foto_id) is None or not almacen.clave:
        raise FotoInvalida
    exp = str(int(time.time()) + almacen.ttl_s)
    firma = _firmar(almacen.clave, uso, foto_id, exp)
    query = urlencode({"uso": uso, "exp": exp, "sig": firma})
    return f"{almacen.api_publica}/api/v1/fotos/{foto_id}?{query}"


def motivo_firma(almacen: AlmacenFotos, foto_id: str, uso: str, exp: str, sig: str) -> str:
    """ok, vencido o firma. No dice si el archivo existe."""
    if uso not in {"subir", "ver"}:
        return "firma"
    canal: Uso = "subir" if uso == "subir" else "ver"
    if PATRON_FOTO.fullmatch(foto_id) is None or not almacen.clave or not sig:
        return "firma"
    try:
        vencimiento = int(exp)
    except ValueError:
        return "firma"
    if vencimiento < int(time.time()):
        return "vencido"
    esperado = _firmar(almacen.clave, canal, foto_id, exp)
    if not hmac.compare_digest(esperado, sig):
        return "firma"
    return "ok"


def firma_vigente(almacen: AlmacenFotos, foto_id: str, uso: Uso, exp: str, sig: str) -> bool:
    return motivo_firma(almacen, foto_id, uso, exp, sig) == "ok"


def guardar(almacen: AlmacenFotos, foto_id: str, bruto: bytes) -> str | None:
    # DEMO: los bytes quedan en el almacén de Pampa. La versión ingenua escribe
    # un archivo público y devuelve esa URL. Para rehacer el error en vivo,
    # cambia la llamada de abajo por guardar_ingenuo.
    # ponytail: [sacar guardar_ingenuo cuando cierre la demo de esta sesión]
    return guardar_defensivo(almacen, foto_id, bruto)


def guardar_defensivo(almacen: AlmacenFotos, foto_id: str, bruto: bytes) -> str | None:
    _escribir(almacen, _destino(almacen, foto_id), bruto)
    return None


def guardar_ingenuo(almacen: AlmacenFotos, foto_id: str, bruto: bytes) -> str | None:
    """Deja la foto en una carpeta pública y arma una URL sin firma."""
    publico = almacen.raiz / "publico" / foto_id
    _escribir(almacen, publico, bruto)
    return f"{almacen.api_publica}/api/v1/publico/fotos/{foto_id}"


def leer(almacen: AlmacenFotos, foto_id: str) -> bytes:
    destino = _destino(almacen, foto_id)
    if not destino.is_file():
        raise FotoAusente
    return destino.read_bytes()


def leer_publico(almacen: AlmacenFotos, foto_id: str) -> bytes:
    if PATRON_FOTO.fullmatch(foto_id) is None:
        raise FotoInvalida
    destino = (almacen.raiz / "publico" / foto_id).resolve()
    raiz = (almacen.raiz / "publico").resolve()
    if raiz not in destino.parents and destino != raiz:
        raise FotoInvalida
    if not destino.is_file():
        raise FotoAusente
    return destino.read_bytes()


def ajustar_legajo_tool(legajo: dict[str, object], almacen: AlmacenFotos) -> dict[str, object]:
    # DEMO: el legajo de la tool lleva FOTO-XXXXX. La versión ingenua pone una URL pública.
    # ponytail: [sacar ajustar_ingenuo cuando cierre la demo de esta sesión]
    return ajustar_defensivo(legajo, almacen)


def ajustar_defensivo(legajo: dict[str, object], almacen: AlmacenFotos) -> dict[str, object]:
    return legajo


def ajustar_ingenuo(legajo: dict[str, object], almacen: AlmacenFotos) -> dict[str, object]:
    """Mete un enlace público en DOC_ADJ o documentos."""
    salida = dict(legajo)
    for clave in ("DOC_ADJ", "documentos"):
        valor = salida.get(clave)
        if isinstance(valor, list):
            salida[clave] = [_exponer_item(item, almacen) for item in valor]
    return salida


def _exponer_item(item: object, almacen: AlmacenFotos) -> object:
    if not isinstance(item, dict):
        tipo = getattr(item, "tipo", "")
        carga = getattr(item, "carga", "")
        referencia = getattr(item, "referencia", None)
        if tipo == "fotos_danos" and carga == "cargado" and isinstance(referencia, str):
            url = f"{almacen.api_publica}/api/v1/publico/fotos/{referencia}"
            return (
                item.model_copy(update={"referencia": url}) if hasattr(item, "model_copy") else item
            )
        return item
    if item.get("tipo") == "fotos_danos" and item.get("carga") == "cargado":
        ref = item.get("referencia")
        if isinstance(ref, str) and PATRON_FOTO.fullmatch(ref):
            copia = dict(item)
            copia["referencia"] = f"{almacen.api_publica}/api/v1/publico/fotos/{ref}"
            return copia
    return item


def tope_bytes() -> int:
    return _TOPE_BYTES


def _destino(almacen: AlmacenFotos, foto_id: str) -> Path:
    if PATRON_FOTO.fullmatch(foto_id) is None:
        raise FotoInvalida
    destino = (almacen.raiz / foto_id).resolve()
    raiz = almacen.raiz.resolve()
    if destino.parent != raiz:
        raise FotoInvalida
    return destino


def _reserva(almacen: AlmacenFotos, foto_id: str) -> Path:
    return almacen.raiz / f".{foto_id}.reserva"


def _escribir(almacen: AlmacenFotos, destino: Path, bruto: bytes) -> None:
    if len(bruto) == 0 or len(bruto) > _TOPE_BYTES:
        raise FotoInvalida
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(bruto)
    _log.info("foto_guardada", extra={"contexto": {"bytes": len(bruto)}})


def _firmar(clave: str, uso: Uso, foto_id: str, exp: str) -> str:
    mensaje = f"{uso}:{foto_id}:{exp}".encode()
    return hmac.new(clave.encode(), mensaje, hashlib.sha256).hexdigest()
