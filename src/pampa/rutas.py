"""Ubica el directorio data desde el entorno o desde el directorio actual."""

from pathlib import Path

from pampa.config import Ajustes

_MARCA = Path("documentos_por_tipo.yaml")


def directorio_datos(ajustes: Ajustes | None = None) -> Path:
    cfg = ajustes if ajustes is not None else Ajustes()
    if cfg.dir_datos:
        ruta = Path(cfg.dir_datos)
        if not (ruta / _MARCA).is_file():
            raise FileNotFoundError("PAMPA_DIR_DATOS no contiene el catálogo.")
        return ruta
    actual = Path.cwd().resolve()
    for candidato in [actual, *actual.parents]:
        posible = candidato / "data" / _MARCA
        if posible.is_file():
            return posible.parent
    raise FileNotFoundError("No se encontró data/documentos_por_tipo.yaml.")
