"""Une el almacén con el núcleo para la CLI y el endpoint."""

from pathlib import Path

from pampa.almacen import Almacen, cargar_almacen, escribir_lote
from pampa.catalogo import cargar_catalogo
from pampa.generar import construir_lote
from pampa.modelos import Catalogo, Denuncia, ResultadoRevision
from pampa.revisar import revisar_denuncia


class DenunciaNoEncontrada(Exception):
    def __init__(self, id_denuncia: str) -> None:
        self.id_denuncia = id_denuncia
        super().__init__(id_denuncia)


def generar_muestra(directorio: Path) -> tuple[int, int]:
    catalogo = cargar_catalogo(directorio / "documentos_por_tipo.yaml")
    polizas, denuncias = construir_lote(catalogo)
    escribir_lote(directorio, polizas, denuncias)
    return len(polizas), len(denuncias)


def revisar_por_id(directorio: Path, id_denuncia: str) -> ResultadoRevision:
    catalogo, almacen = _cargar(directorio)
    denuncia = almacen.denuncias.get(id_denuncia)
    if denuncia is None:
        raise DenunciaNoEncontrada(id_denuncia)
    return _revisar(denuncia, almacen, catalogo)


def revisar_denuncia_recibida(directorio: Path, denuncia: Denuncia) -> ResultadoRevision:
    catalogo, almacen = _cargar(directorio)
    return _revisar(denuncia, almacen, catalogo)


def revisar_todas(directorio: Path) -> list[ResultadoRevision]:
    catalogo, almacen = _cargar(directorio)
    return [_revisar(denuncia, almacen, catalogo) for denuncia in almacen.listar_denuncias()]


def _cargar(directorio: Path) -> tuple[Catalogo, Almacen]:
    # DEMO: cada revisión vuelve a leer el YAML y la muestra. Si agregas un
    # documento en data/documentos_por_tipo.yaml, el siguiente comando ya lo
    # pide. Para rehacerlo en vivo, edita ese archivo y corre de nuevo.
    # ponytail: [cache con recarga si el lote crece por encima de la muestra]
    catalogo = cargar_catalogo(directorio / "documentos_por_tipo.yaml")
    return catalogo, cargar_almacen(directorio)


def _revisar(denuncia: Denuncia, almacen: Almacen, catalogo: Catalogo) -> ResultadoRevision:
    return revisar_denuncia(denuncia, almacen.polizas.get(denuncia.poliza_id), catalogo)
