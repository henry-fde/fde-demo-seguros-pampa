"""Normalización de patentes y fechas de la muestra."""

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Literal


# DEMO: las patentes se comparan en mayúsculas y solo con letras y números.
# «QQ 002 ZZ» y «qq002zz» quedan iguales. Para rehacerlo en vivo, cambia
# normalizar_patente.
# ponytail: [formato Mercosur estricto si el CRM lo exige en HO2]
def normalizar_patente(valor: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "", valor).upper()


# DEMO: una fecha ambigua se lee día/mes/año, como en el uso de la aseguradora.
# 03/04/2026 es el 3 de abril. Para rehacerlo en vivo, reordena FORMATOS_FECHA.
# ponytail: [aceptar solo ISO 8601 cuando el CRM unifique la carga]
FORMATOS_FECHA: tuple[str, ...] = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%Y/%m/%d",
)


def normalizar_fecha(valor: str) -> date | None:
    texto = valor.strip()
    if not texto:
        return None
    for formato in FORMATOS_FECHA:
        try:
            return datetime.strptime(texto, formato).date()
        except ValueError:
            continue
    return None


MotivoFecha = Literal["ok", "falta_anio", "ambigua", "invalida"]


@dataclass(frozen=True)
class FechaDicha:
    motivo: MotivoFecha
    fecha: date | None = None


_MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}


# DEMO: una fecha dicha en español se lee día, mes y año.
# «3 de abril de 2026», «03/04/2026» y «3-4-2026» son el 3 de abril de 2026.
# Si falta el año, no se inventa. Si no hay una sola lectura, se pregunta.
# Para rehacerlo en vivo, cambia leer_fecha_dicha.
# ponytail: [unificar con normalizar_fecha cuando la muestra también traiga frases]
def leer_fecha_dicha(valor: str, hoy: date | None = None) -> FechaDicha:
    texto = _plegar_fecha(valor)
    if texto.startswith("el "):
        texto = texto[3:]
    relativa = _fecha_relativa(texto, hoy)
    if relativa is not None:
        return relativa
    frase = _fecha_en_palabras(texto)
    if frase is not None:
        return frase
    numerica = _fecha_numerica(texto)
    if numerica is not None:
        return numerica
    return FechaDicha("invalida")


_PALABRAS_DIA = {
    "un": 1,
    "uno": 1,
    "dos": 2,
    "tres": 3,
    "cuatro": 4,
    "cinco": 5,
    "seis": 6,
    "siete": 7,
    "ocho": 8,
    "nueve": 9,
    "diez": 10,
}
_TOPE_DIAS = 10


# DEMO: «hoy», «ayer», «anteayer» y «hace N días» se cuentan desde el día
# de America/Argentina/Buenos_Aires que pasa quien llama. N es un número o
# una palabra, de uno a diez. Para rehacerlo en vivo, cambia _fecha_relativa.
# ponytail: [zona del CRM si la operación no es Argentina]
def _fecha_relativa(texto: str, hoy: date | None) -> FechaDicha | None:
    dias = _dias_relativos(texto)
    if dias is None:
        return None
    if dias < 0 or hoy is None:
        return FechaDicha("invalida")
    return FechaDicha("ok", hoy - timedelta(days=dias))


def _dias_relativos(texto: str) -> int | None:
    fijos = {"hoy": 0, "ayer": 1, "anteayer": 2}
    if texto in fijos:
        return fijos[texto]
    hallado = re.fullmatch(r"hace ([a-z0-9]+) dias?", texto)
    if hallado is None:
        return None
    token = hallado.group(1)
    if token.isdigit():
        numero = int(token)
        return numero if 1 <= numero <= _TOPE_DIAS else -1
    return _PALABRAS_DIA.get(token, -1)


def _fecha_en_palabras(texto: str) -> FechaDicha | None:
    completa = re.fullmatch(r"(\d{1,2}) de ([a-z]+) (?:de|del) (\d{2,4})", texto)
    if completa is not None:
        return _armar_fecha(completa.group(1), completa.group(2), completa.group(3), palabras=True)
    sin_anio = re.fullmatch(r"(\d{1,2}) de ([a-z]+)", texto)
    if sin_anio is not None:
        return _armar_fecha(sin_anio.group(1), sin_anio.group(2), None, palabras=True)
    return None


def _fecha_numerica(texto: str) -> FechaDicha | None:
    iso = re.fullmatch(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", texto)
    if iso is not None:
        return _calendario(int(iso.group(1)), int(iso.group(2)), int(iso.group(3)))
    dia_mes_anio = re.fullmatch(r"(\d{1,2})[-/](\d{1,2})[-/](\d{2,4})", texto)
    if dia_mes_anio is not None:
        return _armar_fecha(
            dia_mes_anio.group(1),
            dia_mes_anio.group(2),
            dia_mes_anio.group(3),
            palabras=False,
        )
    dia_mes = re.fullmatch(r"(\d{1,2})[-/](\d{1,2})", texto)
    if dia_mes is not None:
        return _armar_fecha(dia_mes.group(1), dia_mes.group(2), None, palabras=False)
    return None


def _armar_fecha(dia: str, mes: str, anio: str | None, *, palabras: bool) -> FechaDicha:
    numero_mes = _MESES.get(mes) if palabras else _entero(mes)
    numero_dia = _entero(dia)
    if numero_mes is None or numero_dia is None:
        return FechaDicha("invalida")
    if _dia_existe(2024, numero_mes, numero_dia) is None:
        return FechaDicha("invalida")
    if anio is None:
        return FechaDicha("falta_anio")
    if len(anio) != 4:
        return FechaDicha("ambigua")
    return _calendario(int(anio), numero_mes, numero_dia)


def _calendario(anio: int, mes: int, dia: int) -> FechaDicha:
    fecha = _dia_existe(anio, mes, dia)
    if fecha is None:
        return FechaDicha("invalida")
    return FechaDicha("ok", fecha)


def _dia_existe(anio: int, mes: int, dia: int) -> date | None:
    try:
        return date(anio, mes, dia)
    except ValueError:
        return None


def _entero(valor: str) -> int | None:
    if not valor.isdigit():
        return None
    return int(valor)


def _plegar_fecha(valor: str) -> str:
    base = unicodedata.normalize("NFD", valor.strip().lower())
    sin_tilde = "".join(letra for letra in base if unicodedata.category(letra) != "Mn")
    return re.sub(r"\s+", " ", sin_tilde).strip(" .")
