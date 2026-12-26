"""Lote ficticio del piloto de 8 semanas. La semilla fija deja siempre el mismo CSV."""

import csv
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

# DEMO: la semilla 20261226 fija ids, fechas y el sesgo de canal.
# 600 denuncias por canal, 35% y 70% completas, ciclo 41 y 33.
# El guiado recibe más siniestros simples porque la gente eligió el canal.
# ponytail: [pedir el extracto al CRM del partner cuando exista un acceso aprobado]
SEMILLA_PILOTO = 20_261_226
INICIO_INGRESO = date(2026, 10, 5)
DIAS_INGRESO = 56
POR_CANAL = 600
ARCHIVO_PILOTO = Path("piloto") / "resultados_piloto.csv"
HORAS_POR_INCOMPLETA = 1.5

Canal = Literal["tradicional", "guiado"]
TipoSiniestro = Literal[
    "granizo",
    "rotura_cristales",
    "choque_sin_tercero",
    "choque_con_tercero",
    "robo_parcial",
    "robo_total",
]
TIPOS: tuple[TipoSiniestro, ...] = (
    "granizo",
    "rotura_cristales",
    "choque_sin_tercero",
    "choque_con_tercero",
    "robo_parcial",
    "robo_total",
)
TIPOS_SIMPLES: frozenset[str] = frozenset({"granizo", "rotura_cristales", "choque_sin_tercero"})

# Conteos, completas y ciclo medio por tipo. Cierran 210/600, 420/600, 41 y 33.
_PLAN: dict[Canal, dict[TipoSiniestro, tuple[int, int, int]]] = {
    "tradicional": {
        "granizo": (90, 45, 37),
        "rotura_cristales": (90, 45, 34),
        "choque_sin_tercero": (120, 60, 38),
        "choque_con_tercero": (150, 30, 45),
        "robo_parcial": (90, 18, 44),
        "robo_total": (60, 12, 49),
    },
    "guiado": {
        "granizo": (150, 120, 31),
        "rotura_cristales": (150, 120, 29),
        "choque_sin_tercero": (150, 120, 33),
        "choque_con_tercero": (80, 32, 40),
        "robo_parcial": (40, 16, 34),
        "robo_total": (30, 12, 43),
    },
}

_ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_CAMPOS = (
    "id",
    "canal",
    "tipo_siniestro",
    "fecha_denuncia",
    "completa_al_ingresar",
    "horas_extra_liquidador",
    "fecha_cierre",
    "dias_ciclo",
)


class FilaPiloto(BaseModel):
    """Una denuncia del piloto, seguida hasta el cierre. Dato ficticio."""

    model_config = ConfigDict(extra="forbid")

    id: str = Field(pattern=r"^DEN-[A-Z0-9]{5}$")
    canal: Canal
    tipo_siniestro: TipoSiniestro
    fecha_denuncia: date
    completa_al_ingresar: bool
    horas_extra_liquidador: float = Field(ge=0, le=24)
    fecha_cierre: date
    dias_ciclo: int = Field(ge=1, le=120)

    @field_validator("completa_al_ingresar", mode="before")
    @classmethod
    def leer_completa(cls, valor: object) -> object:
        if valor in (True, False):
            return valor
        if valor == "si":
            return True
        if valor == "no":
            return False
        raise ValueError("completa_al_ingresar tiene que ser si o no.")

    @field_validator("horas_extra_liquidador", mode="before")
    @classmethod
    def leer_horas(cls, valor: object) -> object:
        if isinstance(valor, str):
            return float(valor)
        return valor


def ruta_piloto(directorio_datos: Path) -> Path:
    return directorio_datos / ARCHIVO_PILOTO


def construir_piloto(semilla: int = SEMILLA_PILOTO) -> list[FilaPiloto]:
    rng = random.Random(semilla)
    usados: set[str] = set()
    filas: list[FilaPiloto] = []
    for canal in ("tradicional", "guiado"):
        for tipo in TIPOS:
            cantidad, completas, ciclo = _PLAN[canal][tipo]
            filas.extend(
                _bloque(rng, usados, canal, tipo, cantidad, completas, ciclo),
            )
    rng.shuffle(filas)
    _verificar(filas)
    return filas


def escribir_piloto(directorio_datos: Path, filas: list[FilaPiloto] | None = None) -> Path:
    destino = ruta_piloto(directorio_datos)
    destino.parent.mkdir(parents=True, exist_ok=True)
    lote = filas if filas is not None else construir_piloto()
    with destino.open("w", encoding="utf-8", newline="\n") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=_CAMPOS, lineterminator="\n")
        escritor.writeheader()
        for fila in lote:
            escritor.writerow(_a_csv(fila))
    return destino


def cargar_piloto(directorio_datos: Path) -> list[FilaPiloto]:
    ruta = ruta_piloto(directorio_datos)
    if not ruta.is_file():
        raise FileNotFoundError("No está data/piloto/resultados_piloto.csv.")
    with ruta.open(encoding="utf-8", newline="") as archivo:
        crudas = list(csv.DictReader(archivo))
    filas: list[FilaPiloto] = []
    vistos: set[str] = set()
    for indice, cruda in enumerate(crudas, start=2):
        try:
            fila = FilaPiloto.model_validate(cruda)
        except ValidationError as exc:
            raise ValueError(f"Fila inválida en resultados_piloto.csv:{indice}.") from exc
        if fila.id in vistos:
            raise ValueError(f"Id repetido en resultados_piloto.csv:{indice}.")
        vistos.add(fila.id)
        filas.append(fila)
    _verificar(filas)
    return filas


def _bloque(
    rng: random.Random,
    usados: set[str],
    canal: Canal,
    tipo: TipoSiniestro,
    cantidad: int,
    completas: int,
    ciclo: int,
) -> list[FilaPiloto]:
    marcas = [True] * completas + [False] * (cantidad - completas)
    rng.shuffle(marcas)
    ciclos = _ciclos(rng, cantidad, ciclo)
    bloque: list[FilaPiloto] = []
    for completa, dias in zip(marcas, ciclos, strict=True):
        denuncia = INICIO_INGRESO + timedelta(days=rng.randrange(DIAS_INGRESO))
        bloque.append(
            FilaPiloto(
                id=_nuevo_id(rng, usados),
                canal=canal,
                tipo_siniestro=tipo,
                fecha_denuncia=denuncia,
                completa_al_ingresar=completa,
                horas_extra_liquidador=0.0 if completa else HORAS_POR_INCOMPLETA,
                fecha_cierre=denuncia + timedelta(days=dias),
                dias_ciclo=dias,
            )
        )
    return bloque


def _ciclos(rng: random.Random, cantidad: int, media: int) -> list[int]:
    dias = [media] * cantidad
    pares = cantidad // 2
    for indice in range(pares):
        delta = rng.choice((-2, -1, 0, 1, 2))
        dias[indice] += delta
        dias[cantidad - 1 - indice] -= delta
    if any(valor < 1 for valor in dias):
        raise ValueError("El ciclo quedó fuera de rango.")
    rng.shuffle(dias)
    return dias


def _nuevo_id(rng: random.Random, usados: set[str]) -> str:
    while True:
        cuerpo = "".join(rng.choice(_ALFABETO) for _ in range(5))
        candidato = f"DEN-{cuerpo}"
        if candidato not in usados:
            usados.add(candidato)
            return candidato


def _a_csv(fila: FilaPiloto) -> dict[str, str]:
    horas = "0" if fila.completa_al_ingresar else "1.5"
    return {
        "id": fila.id,
        "canal": fila.canal,
        "tipo_siniestro": fila.tipo_siniestro,
        "fecha_denuncia": fila.fecha_denuncia.isoformat(),
        "completa_al_ingresar": "si" if fila.completa_al_ingresar else "no",
        "horas_extra_liquidador": horas,
        "fecha_cierre": fila.fecha_cierre.isoformat(),
        "dias_ciclo": str(fila.dias_ciclo),
    }


def _verificar(filas: list[FilaPiloto]) -> None:
    if len(filas) != POR_CANAL * 2:
        raise ValueError(f"El piloto tiene {len(filas)} denuncias.")
    por_canal: dict[str, list[FilaPiloto]] = {"tradicional": [], "guiado": []}
    fechas = [fila.fecha_denuncia for fila in filas]
    fuera = min(fechas) < INICIO_INGRESO or max(fechas) >= INICIO_INGRESO + timedelta(
        days=DIAS_INGRESO
    )
    if fuera:
        raise ValueError("Hay una fecha de denuncia fuera de las 8 semanas.")
    for fila in filas:
        if fila.fecha_cierre != fila.fecha_denuncia + timedelta(days=fila.dias_ciclo):
            raise ValueError(f"{fila.id} no cierra con sus días de ciclo.")
        esperado = 0.0 if fila.completa_al_ingresar else HORAS_POR_INCOMPLETA
        if fila.horas_extra_liquidador != esperado:
            raise ValueError(f"{fila.id} no trae 1,5 horas por incompleta.")
        por_canal[fila.canal].append(fila)
    _cerrar_canal(por_canal["tradicional"], completas=210, ciclo=41)
    _cerrar_canal(por_canal["guiado"], completas=420, ciclo=33)
    simples_trad = sum(
        1 for fila in por_canal["tradicional"] if fila.tipo_siniestro in TIPOS_SIMPLES
    )
    simples_guiado = sum(1 for fila in por_canal["guiado"] if fila.tipo_siniestro in TIPOS_SIMPLES)
    if simples_guiado <= simples_trad:
        raise ValueError("El canal guiado tiene que traer más siniestros simples.")


def _cerrar_canal(filas: list[FilaPiloto], *, completas: int, ciclo: int) -> None:
    if len(filas) != POR_CANAL:
        raise ValueError(f"El canal tiene {len(filas)} denuncias.")
    halladas = sum(1 for fila in filas if fila.completa_al_ingresar)
    if halladas != completas:
        raise ValueError(f"El canal quedó en {halladas} completas.")
    suma = sum(fila.dias_ciclo for fila in filas)
    if suma != ciclo * POR_CANAL:
        raise ValueError(f"El ciclo medio no cierra en {ciclo} días.")
