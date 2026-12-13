"""Carga los YAML de catálogo. Valida el esquema antes de usarlos."""

from pathlib import Path

import yaml
from pydantic import ValidationError

from pampa.modelos import CamposCrm, Catalogo, ReglasCrm, SecretosTool


def cargar_catalogo(ruta: Path) -> Catalogo:
    crudo = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    try:
        return Catalogo.model_validate(crudo)
    except ValidationError as exc:
        raise ValueError(f"Catálogo inválido ({_campos(exc)}).") from None


def cargar_campos_crm(ruta: Path) -> CamposCrm:
    crudo = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    try:
        return CamposCrm.model_validate(crudo)
    except ValidationError as exc:
        raise ValueError(f"Campos de CRM inválidos ({_campos(exc)}).") from None


def cargar_secretos_tool(ruta: Path) -> list[str]:
    crudo = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    try:
        return SecretosTool.model_validate(crudo).activos
    except ValidationError as exc:
        raise ValueError(f"Secretos de la tool inválidos ({_campos(exc)}).") from None


def cargar_reglas_crm(ruta: Path) -> ReglasCrm:
    crudo = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    try:
        return ReglasCrm.model_validate(crudo)
    except ValidationError as exc:
        raise ValueError(f"Reglas del CRM inválidas ({_campos(exc)}).") from None


def _campos(exc: ValidationError) -> str:
    nombres = [str(error["loc"][0]) for error in exc.errors() if error["loc"]]
    return ", ".join(nombres) if nombres else "esquema"
