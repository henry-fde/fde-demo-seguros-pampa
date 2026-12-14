"""Ajustes leídos del entorno. Ningún secreto vive en el código."""

import re
from urllib.parse import urlparse

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ORIGENES_LOCALES = "http://127.0.0.1:8000,http://localhost:8000"


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PAMPA_",
        env_prefix_target="variable",
        env_file=".env",
        env_file_encoding="utf-8",
        # Una línea vacía en .env no pisa el default. El ejemplo trae varias así.
        env_ignore_empty=True,
        extra="ignore",
        populate_by_name=True,
    )

    entorno: str = "local"
    nivel_log: str = "INFO"
    origenes_cors: str = _ORIGENES_LOCALES
    limite_por_minuto: int = Field(default=60, ge=1, le=600)
    dir_datos: str = ""
    # El prefijo PAMPA_ no aplica a los alias. El valor del secreto no tiene default.
    tool_secret_header: str = Field(
        default="x-faro-tool-secret",
        validation_alias="TOOL_SECRET_HEADER",
    )
    tool_secret: str = Field(default="", validation_alias="TOOL_SECRET")
    # El prefijo PAMPA_ no aplica al alias. Vacío: la tool arma el legajo y no llama al CRM.
    crm_url: str = Field(default="", validation_alias="CRM_BASE_URL")
    # El prefijo PAMPA_ no aplica a estos alias. Vacío: nadie ve un legajo.
    oidc_issuer: str = Field(default="", validation_alias="PAMPA_OIDC_ISSUER")
    oidc_client_id: str = Field(
        default="pampa-liquidadores",
        validation_alias="PAMPA_OIDC_CLIENT_ID",
    )
    oidc_client_secret: str = Field(default="", validation_alias="PAMPA_OIDC_CLIENT_SECRET")
    foto_firma: str = Field(default="", validation_alias="PAMPA_FOTO_FIRMA")
    foto_dir: str = Field(default="", validation_alias="PAMPA_FOTO_DIR")
    api_publica: str = Field(
        default="http://127.0.0.1:8000",
        validation_alias="PAMPA_API_PUBLICA",
    )
    langfuse_public_key: str = Field(default="", validation_alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str = Field(default="", validation_alias="LANGFUSE_SECRET_KEY")
    langfuse_base_url: str = Field(default="", validation_alias="LANGFUSE_BASE_URL")
    langfuse_host: str = Field(default="", validation_alias="LANGFUSE_HOST")

    @field_validator("entorno")
    @classmethod
    def entorno_conocido(cls, valor: str) -> str:
        if valor not in {"local", "produccion"}:
            raise ValueError("PAMPA_ENTORNO debe ser local o produccion.")
        return valor

    @field_validator("nivel_log")
    @classmethod
    def nivel_en_mayusculas(cls, valor: str) -> str:
        normalizado = valor.upper()
        if normalizado not in {"DEBUG", "INFO", "WARNING", "ERROR"}:
            raise ValueError("PAMPA_NIVEL_LOG no es un nivel válido.")
        return normalizado

    @field_validator("crm_url")
    @classmethod
    def crm_sin_credenciales(cls, valor: str) -> str:
        texto = valor.strip().rstrip("/")
        if not texto:
            return ""
        partes = urlparse(texto)
        if partes.scheme not in {"http", "https"} or partes.hostname is None:
            raise ValueError("CRM_BASE_URL tiene que ser una URL http o https.")
        if partes.username is not None or partes.password is not None:
            raise ValueError("CRM_BASE_URL no puede traer usuario ni contraseña.")
        return texto

    @field_validator("oidc_issuer")
    @classmethod
    def issuer_sin_credenciales(cls, valor: str) -> str:
        texto = valor.strip().rstrip("/")
        if not texto:
            return ""
        partes = urlparse(texto)
        if partes.scheme not in {"http", "https"} or partes.hostname is None:
            raise ValueError("PAMPA_OIDC_ISSUER tiene que ser una URL http o https.")
        if partes.username is not None or partes.password is not None:
            raise ValueError("PAMPA_OIDC_ISSUER no puede traer usuario ni contraseña.")
        return texto

    @field_validator("oidc_client_id")
    @classmethod
    def cliente_oidc(cls, valor: str) -> str:
        texto = valor.strip()
        if not texto:
            return ""
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}", texto) is None:
            raise ValueError("PAMPA_OIDC_CLIENT_ID tiene un formato inválido.")
        return texto

    @field_validator("oidc_client_secret")
    @classmethod
    def secreto_oidc(cls, valor: str) -> str:
        return valor.strip()

    @field_validator("api_publica")
    @classmethod
    def api_sin_credenciales(cls, valor: str) -> str:
        texto = valor.strip().rstrip("/")
        if not texto:
            return "http://127.0.0.1:8000"
        partes = urlparse(texto)
        if partes.scheme not in {"http", "https"} or partes.hostname is None:
            raise ValueError("PAMPA_API_PUBLICA tiene que ser una URL http o https.")
        if partes.username is not None or partes.password is not None:
            raise ValueError("PAMPA_API_PUBLICA no puede traer usuario ni contraseña.")
        return texto

    @field_validator("langfuse_base_url", "langfuse_host")
    @classmethod
    def langfuse_sin_credenciales(cls, valor: str) -> str:
        texto = valor.strip().rstrip("/")
        if not texto:
            return ""
        partes = urlparse(texto)
        if partes.scheme not in {"http", "https"} or partes.hostname is None:
            raise ValueError("LANGFUSE_BASE_URL tiene que ser una URL http o https.")
        if partes.username is not None or partes.password is not None:
            raise ValueError("LANGFUSE_BASE_URL no puede traer usuario ni contraseña.")
        return texto

    def origen_langfuse(self) -> str:
        return self.langfuse_base_url or self.langfuse_host

    def origenes(self) -> list[str]:
        lista = [parte.strip() for parte in self.origenes_cors.split(",") if parte.strip()]
        if not lista or "*" in lista:
            raise ValueError("Indica orígenes CORS explícitos. El comodín no está permitido.")
        return lista
