"""Comandos locales: generar la muestra, revisar denuncias y mostrar el legajo."""

import argparse
import io
import json
import re
import shutil
import sys
from pathlib import Path

from pydantic import ValidationError

from pampa.config import Ajustes
from pampa.guiar import comparar_legajos
from pampa.modelos import (
    DocumentoPendiente,
    PedidoGuiado,
    ResultadoGuiado,
    ResultadoRevision,
    ValorLegajo,
)
from pampa.registro import configurar_registro, logger_pampa
from pampa.rutas import directorio_datos
from pampa.servicio import DenunciaNoEncontrada, generar_muestra, revisar_por_id, revisar_todas

_log = logger_pampa("cli")
_PATRON_DENUNCIA = re.compile(r"^DEN-[A-Z0-9]{5}$")
_CIERRE = "El estado no es un veredicto de cobertura."
_COMANDOS = "Indica un comando: datos, revisar o legajo."
_HUECO = "   "
_TITULO_GENERICO = "Genérico. Lo lee quien denuncia."
_TITULO_CRM = "CRM. Lo carga Paula."


def main(argv: list[str] | None = None) -> None:
    raise SystemExit(ejecutar(argv))


def ejecutar(argv: list[str] | None = None) -> int:
    _salida_utf8()
    try:
        ajustes = Ajustes()
    except ValueError:
        print("Revisa las variables de entorno. Hay un valor que no se puede usar.")
        return 1
    configurar_registro(ajustes.nivel_log)
    parser = _parser()
    args = parser.parse_args(argv)
    comando = args.comando
    if not isinstance(comando, str):
        print(_COMANDOS)
        return 2
    try:
        directorio = directorio_datos(ajustes)
        if comando == "datos":
            polizas, denuncias = generar_muestra(directorio)
            print(f"Se escribieron {polizas} pólizas y {denuncias} denuncias.")
            return 0
        if comando == "revisar":
            return _revisar(directorio, args)
        if comando == "legajo":
            return _legajo(directorio, args)
    except FileNotFoundError:
        _log.error("datos_no_encontrados")
        print(
            "No se encontraron los datos de muestra. Corre el comando desde la raíz del proyecto."
        )
        return 1
    except ValueError as exc:
        _log.error("no_se_pudo_completar", extra={"contexto": {"mensaje": str(exc)}})
        print(str(exc))
        return 1
    print(_COMANDOS)
    return 2


def _revisar(directorio: object, args: argparse.Namespace) -> int:
    from pathlib import Path

    if not isinstance(directorio, Path):
        print("No se encontraron los datos de muestra.")
        return 1
    todas = args.todas
    id_denuncia = args.id_denuncia
    if not isinstance(todas, bool) or not (id_denuncia is None or isinstance(id_denuncia, str)):
        print("Indica un id de denuncia o --todas.")
        return 2
    if todas == bool(id_denuncia):
        print("Indica un id de denuncia o --todas.")
        return 2
    if todas:
        print(_formatear_resumen(revisar_todas(directorio)))
        return 0
    if id_denuncia is None or _PATRON_DENUNCIA.fullmatch(id_denuncia) is None:
        print("El identificador de denuncia no tiene el formato DEN-XXXXX.")
        return 2
    try:
        resultado = revisar_por_id(directorio, id_denuncia)
    except DenunciaNoEncontrada:
        print(f"No existe la denuncia {id_denuncia}.")
        return 2
    print(_formatear_una(resultado))
    return 0


def _formatear_resumen(resultados: list[ResultadoRevision]) -> str:
    completas = sum(1 for resultado in resultados if resultado.estado == "completa")
    incompletas = len(resultados) - completas
    return "\n".join(
        [
            f"Denuncias revisadas: {len(resultados)}",
            f"Completas: {completas}",
            f"Incompletas: {incompletas}",
            _CIERRE,
        ]
    )


def _formatear_una(resultado: ResultadoRevision) -> str:
    lineas = [f"Denuncia {resultado.id_denuncia}", f"Estado: {resultado.estado}", "Faltantes:"]
    if resultado.faltantes:
        lineas.extend(f"- {item.clase}: {item.descripcion}" for item in resultado.faltantes)
    else:
        lineas.append("- Ninguno")
    lineas.append("Alertas:")
    if resultado.alertas:
        lineas.extend(f"- {item.descripcion}" for item in resultado.alertas)
    else:
        lineas.append("- Ninguna")
    lineas.append(_CIERRE)
    return "\n".join(lineas)


def _legajo(directorio: object, args: argparse.Namespace) -> int:
    if not isinstance(directorio, Path):
        print("No se encontraron los datos de muestra.")
        return 1
    archivo = args.archivo
    comparar = args.comparar
    if not isinstance(archivo, str) or not isinstance(comparar, bool):
        print("Indica un archivo JSON y agrega --comparar.")
        return 2
    if not comparar:
        print("Agrega --comparar para ver el legajo genérico y el del CRM.")
        return 2
    camino = Path(archivo)
    if camino.suffix.lower() != ".json" or not camino.is_file():
        print("Indica un archivo JSON con los siete textos de la tool.")
        return 2
    try:
        bruto = json.loads(camino.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        print("No se pudo leer el archivo como JSON.")
        return 1
    try:
        pedido = PedidoGuiado.model_validate(bruto)
    except ValidationError:
        print("El archivo tiene que traer los siete textos de la tool.")
        return 1
    generico, crm = comparar_legajos(directorio, pedido)
    print(formatear_comparacion(generico, crm))
    return 0


def formatear_comparacion(
    generico: ResultadoGuiado,
    crm: ResultadoGuiado,
    columnas: int | None = None,
) -> str:
    if columnas is None:
        columnas = shutil.get_terminal_size().columns
    if generico.legajo is None or crm.legajo is None:
        cuerpo = _sin_legajo(generico)
    else:
        cuerpo = _juntar(
            _bloque(_TITULO_GENERICO, generico.legajo),
            _bloque(_TITULO_CRM, crm.legajo),
            columnas,
        )
    return "\n".join(
        [
            f"Estado: {generico.estado}",
            cuerpo,
            _senales(generico),
            generico.siguiente_paso,
            _CIERRE,
        ]
    )


def _senales(resultado: ResultadoGuiado) -> str:
    lineas = ["Señales para revisión (no van en el legajo):"]
    if not resultado.senales_para_revision:
        lineas.append("- Ninguna")
        return "\n".join(lineas)
    lineas.extend(
        f"- {senal.codigo}: {senal.descripcion} Dato: {senal.dato}"
        for senal in resultado.senales_para_revision
    )
    return "\n".join(lineas)


def _sin_legajo(resultado: ResultadoGuiado) -> str:
    lineas = ["Todavía no hay legajo para comparar.", "Faltantes:"]
    if resultado.faltantes:
        lineas.extend(f"- {item.pregunta}" for item in resultado.faltantes)
    else:
        lineas.append("- Ninguno")
    return "\n".join(lineas)


def _bloque(titulo: str, legajo: dict[str, ValorLegajo]) -> list[str]:
    lineas = [titulo]
    for clave, valor in legajo.items():
        lineas.extend(_campo(clave, valor))
    return lineas


def _campo(clave: str, valor: ValorLegajo) -> list[str]:
    if isinstance(valor, str):
        return [f"{clave}: {valor}"]
    return [f"{clave}:", *(f"  {_documento(item)}" for item in valor)]


def _documento(item: DocumentoPendiente) -> str:
    return f"{item.tipo} (pendiente de carga)"


def _juntar(izquierda: list[str], derecha: list[str], columnas: int) -> str:
    ancho = max(len(linea) for linea in izquierda)
    if ancho + len(_HUECO) + max(len(linea) for linea in derecha) > columnas:
        return "\n".join(izquierda) + "\n\n" + "\n".join(derecha)
    alto = max(len(izquierda), len(derecha))
    filas: list[str] = []
    for indice in range(alto):
        izquierda_fila = izquierda[indice] if indice < len(izquierda) else ""
        derecha_fila = derecha[indice] if indice < len(derecha) else ""
        filas.append(f"{izquierda_fila.ljust(ancho)}{_HUECO}{derecha_fila}".rstrip())
    return "\n".join(filas)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pampa",
        description="Pre-valida denuncias de auto. No decide la cobertura.",
    )
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("datos", help="Regenera polizas.csv y denuncias.json con la semilla fija.")
    revisar = sub.add_parser("revisar", help="Revisa una denuncia o resume el lote.")
    revisar.add_argument("id_denuncia", nargs="?")
    revisar.add_argument("--todas", action="store_true", help="Resume cuántas están completas.")
    legajo = sub.add_parser(
        "legajo",
        help="Muestra el legajo de una denuncia guiada, sin secreto ni créditos.",
    )
    legajo.add_argument("archivo", help="JSON con los siete textos de la tool.")
    legajo.add_argument(
        "--comparar",
        action="store_true",
        help="Muestra el formato genérico y el CRM, uno al lado del otro.",
    )
    return parser


def _salida_utf8() -> None:
    for canal in (sys.stdout, sys.stderr):
        if isinstance(canal, io.TextIOWrapper):
            canal.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    main()
