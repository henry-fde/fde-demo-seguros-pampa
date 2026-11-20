"""Armado de denuncias ficticias para las pruebas."""

from pathlib import Path

from pampa.modelos import Catalogo, Denuncia, Documento, Poliza, ResultadoRevision

RAIZ = Path(__file__).resolve().parents[1]
DATOS = RAIZ / "data"

PROHIBIDO = ("aprobad", "cubiert", "indemniz", "rechazad", "sin cobertura", "con cobertura")


def poliza_vigente(**cambios: object) -> Poliza:
    base: dict[str, object] = {
        "numero": "POL-TEST1",
        "titular": "Titular ficticio 99",
        "vigencia_desde": "2026-01-01",
        "vigencia_hasta": "2026-12-31",
        "patente": "QQ 099 ZZ",
        "cobertura": "todo riesgo",
    }
    base.update(cambios)
    return Poliza.model_validate(base)


def denuncia_completa(catalogo: Catalogo, tipo: str = "granizo", **cambios: object) -> Denuncia:
    info = catalogo.tipos[tipo]
    documentos = [
        Documento(nombre=f"{doc.codigo}-demo.pdf", tipo=doc.codigo, fecha="2026-04-04").model_dump()
        for doc in info.documentos
    ]
    tercero = None
    if tipo == "choque_con_tercero":
        tercero = {"nombre": "Tercero ficticio 99", "patente": "RR 099 ZZ"}
    base: dict[str, object] = {
        "id": "DEN-TEST1",
        "poliza_id": "POL-TEST1",
        "fecha_siniestro": "2026-04-03",
        "fecha_denuncia": "2026-04-04",
        "tipo": tipo,
        "relato": "Granizó sobre el capó del vehículo de muestra.",
        "tercero": tercero,
        "documentos": documentos,
    }
    base.update(cambios)
    return Denuncia.model_validate(base)


def sin_veredicto(resultado: ResultadoRevision) -> None:
    texto = resultado.model_dump_json().lower()
    for palabra in PROHIBIDO:
        assert palabra not in texto
