"""Ajustes leídos del entorno. Ningún secreto vive en el código."""

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ORIGENES_LOCALES = "http://127.0.0.1:8000,http://localhost:8000"


class Ajustes(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="PAMPA_",
        env_prefix_target="variable",
        env_file=".env",
        env_file_encoding="utf-8",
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

    def origenes(self) -> list[str]:
        lista = [parte.strip() for parte in self.origenes_cors.split(",") if parte.strip()]
        if not lista or "*" in lista:
            raise ValueError("Indica orígenes CORS explícitos. El comodín no está permitido.")
        return lista
