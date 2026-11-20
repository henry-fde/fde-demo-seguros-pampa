"""Lectura de la muestra versionada. No escribe desde la API."""

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from pampa.modelos import Denuncia, Poliza

ARCHIVO_POLIZAS = "polizas.csv"
ARCHIVO_DENUNCIAS = "denuncias.json"


@dataclass(frozen=True)
class Almacen:
    polizas: dict[str, Poliza]
    denuncias: dict[str, Denuncia]
    orden_denuncias: list[str]

    def listar_denuncias(self) -> list[Denuncia]:
        return [self.denuncias[identificador] for identificador in self.orden_denuncias]

    def listar_polizas(self) -> list[Poliza]:
        return list(self.polizas.values())


def cargar_almacen(directorio: Path) -> Almacen:
    polizas = _leer_polizas(directorio / ARCHIVO_POLIZAS)
    denuncias, orden = _leer_denuncias(directorio / ARCHIVO_DENUNCIAS)
    return Almacen(polizas=polizas, denuncias=denuncias, orden_denuncias=orden)


def escribir_lote(directorio: Path, polizas: list[Poliza], denuncias: list[Denuncia]) -> None:
    ruta_csv = directorio / ARCHIVO_POLIZAS
    campos = list(Poliza.model_fields)
    with ruta_csv.open("w", encoding="utf-8", newline="\n") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=campos, lineterminator="\n")
        escritor.writeheader()
        for poliza in polizas:
            escritor.writerow(poliza.model_dump())
    ruta_json = directorio / ARCHIVO_DENUNCIAS
    carga = [denuncia.model_dump() for denuncia in denuncias]
    with ruta_json.open("w", encoding="utf-8", newline="\n") as archivo:
        json.dump(carga, archivo, ensure_ascii=False, indent=2)
        archivo.write("\n")


def _leer_polizas(ruta: Path) -> dict[str, Poliza]:
    with ruta.open(encoding="utf-8", newline="") as archivo:
        filas = list(csv.DictReader(archivo))
    polizas: dict[str, Poliza] = {}
    for indice, fila in enumerate(filas):
        try:
            poliza = Poliza.model_validate(fila)
        except ValidationError as exc:
            raise ValueError(f"Póliza inválida en la fila {indice + 1} ({_campos(exc)}).") from None
        if poliza.numero in polizas:
            raise ValueError(f"Póliza repetida en la fila {indice + 1}.")
        polizas[poliza.numero] = poliza
    return polizas


def _leer_denuncias(ruta: Path) -> tuple[dict[str, Denuncia], list[str]]:
    crudo = json.loads(ruta.read_text(encoding="utf-8"))
    if not isinstance(crudo, list):
        raise ValueError("denuncias.json debe ser una lista.")
    denuncias: dict[str, Denuncia] = {}
    orden: list[str] = []
    for indice, fila in enumerate(crudo):
        try:
            denuncia = Denuncia.model_validate(fila)
        except ValidationError as exc:
            raise ValueError(
                f"Denuncia inválida en la posición {indice} ({_campos(exc)})."
            ) from None
        if denuncia.id in denuncias:
            raise ValueError(f"Denuncia repetida en la posición {indice}.")
        denuncias[denuncia.id] = denuncia
        orden.append(denuncia.id)
    return denuncias, orden


def _campos(exc: ValidationError) -> str:
    nombres = [str(error["loc"][0]) for error in exc.errors() if error["loc"]]
    return ", ".join(nombres) if nombres else "esquema"
