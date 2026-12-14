"""Patentes y datos personales fuera de logs, trazas y de la tool hacia Faro."""

from __future__ import annotations

import re
from typing import Any

from pampa.normalizar import normalizar_patente

# Mercosur (AA123BB) antes que el formato viejo (ABC123), para no partir una patente.
_MERCOSUR = re.compile(r"\b[A-Za-z]{2}[\s-]*\d{3}[\s-]*[A-Za-z]{2}\b")
_VIEJO = re.compile(r"\b[A-Za-z]{3}[\s-]*\d{3}\b")
_NOMBRE = re.compile(
    r"\b(?:Titular|Conductor|Tercero) ficticio \d+\b",
    re.IGNORECASE,
)
_CORREO = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_TELEFONO = re.compile(r"\b(?:\+54\s*)?(?:0?11[\s-]*)?\d{3,4}[\s-]?\d{4}\b")
_DNI = re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}\b")

_CLAVES_PATENTE = frozenset({"PAT_VEH", "patente_del_vehiculo", "TER_PAT", "patente_del_tercero"})
_CLAVES_TEXTO = frozenset({"RELATO", "relato", "TER_NOM", "nombre_del_tercero"})


def ocultar_patente_campo(valor: str) -> str:
    """Deja solo los últimos tres caracteres. El CRM sigue con el valor completo."""
    limpio = normalizar_patente(valor)
    if len(limpio) < 4:
        return "[patente]"
    return ("*" * (len(limpio) - 3)) + limpio[-3:]


def enmascarar_texto(valor: str) -> str:
    texto = _MERCOSUR.sub("[patente]", valor)
    texto = _VIEJO.sub("[patente]", texto)
    texto = _NOMBRE.sub("[nombre]", texto)
    texto = _CORREO.sub("[correo]", texto)
    texto = _TELEFONO.sub("[telefono]", texto)
    return _DNI.sub("[dni]", texto)


def enmascarar_estructura(valor: Any) -> Any:
    if isinstance(valor, str):
        return enmascarar_texto(valor)
    if isinstance(valor, list):
        return [enmascarar_estructura(item) for item in valor]
    if isinstance(valor, dict):
        return {str(clave): enmascarar_estructura(item) for clave, item in valor.items()}
    return valor


def enmascarar_legajo_tool(legajo: dict[str, Any]) -> dict[str, Any]:
    """Copia el legajo de la tool. El cuerpo que va al CRM no pasa por acá."""
    salida: dict[str, Any] = {}
    for clave, valor in legajo.items():
        if clave in _CLAVES_PATENTE and isinstance(valor, str) and valor:
            salida[clave] = ocultar_patente_campo(valor)
        elif clave in _CLAVES_TEXTO and isinstance(valor, str):
            salida[clave] = enmascarar_texto(valor)
        else:
            salida[clave] = enmascarar_estructura(valor)
    return salida
