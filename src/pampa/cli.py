"""Comandos locales: generar la muestra y revisar denuncias."""

import argparse
import io
import re
import sys

from pampa.config import Ajustes
from pampa.modelos import ResultadoRevision
from pampa.registro import configurar_registro, logger_pampa
from pampa.rutas import directorio_datos
from pampa.servicio import DenunciaNoEncontrada, generar_muestra, revisar_por_id, revisar_todas

_log = logger_pampa("cli")
_PATRON_DENUNCIA = re.compile(r"^DEN-[A-Z0-9]{5}$")
_CIERRE = "El estado no es un veredicto de cobertura."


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
        print("Indica un comando: datos o revisar.")
        return 2
    try:
        directorio = directorio_datos(ajustes)
        if comando == "datos":
            polizas, denuncias = generar_muestra(directorio)
            print(f"Se escribieron {polizas} pólizas y {denuncias} denuncias.")
            return 0
        if comando == "revisar":
            return _revisar(directorio, args)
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
    print("Indica un comando: datos o revisar.")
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
    return parser


def _salida_utf8() -> None:
    for canal in (sys.stdout, sys.stderr):
        if isinstance(canal, io.TextIOWrapper):
            canal.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    main()
