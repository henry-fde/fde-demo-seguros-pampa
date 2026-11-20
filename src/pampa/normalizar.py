"""Normalización de patentes y fechas de la muestra."""

import re
from datetime import date, datetime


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
