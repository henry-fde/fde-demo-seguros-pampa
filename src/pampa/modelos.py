"""Esquemas de la denuncia, la póliza y el resultado de la pre-validación."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

PATRON_DENUNCIA = r"^DEN-[A-Z0-9]{5}$"
PATRON_POLIZA = r"^POL-[A-Z0-9]{5}$"
EstadoLegajo = Literal["completa", "incompleta"]
CoberturaContratada = Literal["responsabilidad civil", "terceros completo", "todo riesgo"]


class Documento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(default="", max_length=180)
    tipo: str = Field(min_length=1, max_length=64)
    fecha: str = Field(default="", max_length=40)


class Tercero(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(default="", max_length=120)
    patente: str = Field(default="", max_length=20)


class Poliza(BaseModel):
    model_config = ConfigDict(extra="forbid")

    numero: str = Field(pattern=PATRON_POLIZA)
    titular: str = Field(min_length=1, max_length=80)
    vigencia_desde: str = Field(min_length=1, max_length=40)
    vigencia_hasta: str = Field(min_length=1, max_length=40)
    patente: str = Field(min_length=1, max_length=20)
    cobertura: CoberturaContratada


class Denuncia(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=PATRON_DENUNCIA)
    poliza_id: str = Field(pattern=PATRON_POLIZA)
    fecha_siniestro: str = Field(min_length=1, max_length=40)
    fecha_denuncia: str = Field(min_length=1, max_length=40)
    tipo: str = Field(min_length=1, max_length=64)
    relato: str = Field(default="", max_length=2000)
    tercero: Tercero | None = None
    documentos: list[Documento] = Field(default_factory=list, max_length=30)


class Faltante(BaseModel):
    model_config = ConfigDict(extra="forbid")

    clase: Literal["documento", "dato"]
    codigo: str
    descripcion: str


class Alerta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str
    descripcion: str


class ResultadoRevision(BaseModel):
    """Legajo pre-validado. El estado nunca es un veredicto de cobertura."""

    model_config = ConfigDict(extra="forbid")

    id_denuncia: str
    estado: EstadoLegajo = Field(
        description="Legajo completo o incompleto. Nunca es un veredicto de cobertura.",
    )
    faltantes: list[Faltante]
    alertas: list[Alerta]


class PedidoRevision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_denuncia: str | None = Field(default=None, pattern=PATRON_DENUNCIA)
    denuncia: Denuncia | None = None

    @model_validator(mode="after")
    def una_sola_fuente(self) -> "PedidoRevision":
        if (self.id_denuncia is None) == (self.denuncia is None):
            raise ValueError("Indica id_denuncia o denuncia.")
        return self


class DocumentoRequerido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(min_length=1)
    nombre: str = Field(min_length=1)


class DatoRequerido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str = Field(min_length=1)
    nombre: str = Field(min_length=1)


class TipoSiniestro(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1)
    documentos: list[DocumentoRequerido]
    datos: list[DatoRequerido]


class Catalogo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipos: dict[str, TipoSiniestro]


class CampoCrm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre_interno: str = Field(min_length=1)
    tipo: str = Field(min_length=1)
    descripcion: str = Field(min_length=1)
    obligatorio: bool


class CamposCrm(BaseModel):
    model_config = ConfigDict(extra="forbid")

    campos: list[CampoCrm]


class DocumentoDeclarado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: str = Field(min_length=1, max_length=64)


class PedidoGuiado(BaseModel):
    """Lo que el agente juntó en el chat. No trae archivos."""

    model_config = ConfigDict(extra="forbid")

    numero_poliza: str | None = Field(default=None, pattern=PATRON_POLIZA)
    patente: str = Field(default="", max_length=20)
    tipo_siniestro: str = Field(default="", max_length=64)
    fecha_siniestro: str = Field(default="", max_length=40)
    relato: str = Field(default="", max_length=2000)
    tercero: Tercero | None = None
    documentos_declarados: list[DocumentoDeclarado] = Field(default_factory=list, max_length=30)
    formato_legajo: Literal["generico", "crm"] = "generico"

    @model_validator(mode="after")
    def al_menos_un_identificador(self) -> "PedidoGuiado":
        if self.numero_poliza is None and not self.patente.strip():
            raise ValueError("Indica numero_poliza o patente.")
        return self


class FaltanteGuiado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    codigo: str
    descripcion: str
    pregunta: str = Field(description="Frase corta para pedirle este dato a la persona.")


class DocumentoPendiente(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: str
    carga: Literal["pendiente_de_carga"] = "pendiente_de_carga"


ValorLegajo = str | list[DocumentoPendiente]
EstadoGuiado = Literal["incompleta", "lista_para_revision"]


class Salud(BaseModel):
    model_config = ConfigDict(extra="forbid")

    estado: Literal["ok"]


class ResultadoGuiado(BaseModel):
    """Pre-validación conversacional. No es un veredicto de cobertura."""

    model_config = ConfigDict(extra="forbid")

    estado: EstadoGuiado
    faltantes: list[FaltanteGuiado]
    alertas: list[Alerta]
    legajo: dict[str, ValorLegajo] | None = None
    siguiente_paso: str
