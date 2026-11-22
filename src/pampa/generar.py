"""Genera la muestra ficticia. La semilla fija deja siempre el mismo lote."""

import random
from datetime import date, timedelta

from pampa.modelos import Catalogo, CoberturaContratada, Denuncia, Documento, Poliza, Tercero
from pampa.revisar import revisar_denuncia

# DEMO: la semilla 20261120 fija los identificadores y el corte es 14 completas
# y 26 incompletas, con los casos sucios escritos abajo. La fecha de referencia
# del lote es el 2026-11-20, no el reloj del sistema. Para rehacerlo en vivo,
# cambia SEMILLA, corre `uv run pampa datos` y vuelve a mirar el conteo.
# ponytail: [pedir el lote al CRM del partner cuando exista un acceso aprobado]
SEMILLA = 20_261_120
FECHA_REFERENCIA = date(2026, 11, 20)

ID_DOCUMENTO_VACIO = "DEN-DOC0Q"
ID_FECHAS_INVERTIDAS = "DEN-FEC2K"
ID_POLIZA_VENCIDA = "DEN-VEN8C"
ID_PATENTE_REPETIDA = "DEN-PAT7M"
ID_FECHA_ILEGIBLE = "DEN-FEC0X"
POLIZA_VENCIDA = "POL-V3NCQ"
# El «1» no sale del alfabeto de la semilla: esta póliza no mueve el resto del lote.
POLIZA_SENALES = "POL-N3W15"

_ALFABETO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_RESERVADOS = {
    ID_DOCUMENTO_VACIO,
    ID_FECHAS_INVERTIDAS,
    ID_POLIZA_VENCIDA,
    ID_PATENTE_REPETIDA,
    ID_FECHA_ILEGIBLE,
    POLIZA_VENCIDA,
}
_COBERTURAS: tuple[CoberturaContratada, ...] = (
    "responsabilidad civil",
    "terceros completo",
    "todo riesgo",
)
_TIPOS = (
    "choque_con_tercero",
    "choque_sin_tercero",
    "robo_total",
    "robo_parcial",
    "granizo",
    "rotura_cristales",
)
_RELATOS = (
    "El vehículo quedó con el lateral marcado durante una maniobra corta.",
    "Apareció sin el vidrio de una puerta, en un predio de la muestra.",
    "El capó se abolló después de una caída de hielo.",
    "Un golpe en la parte trasera dejó la óptica rota.",
    "Faltan la rueda de auxilio y el estéreo del vehículo de muestra.",
    "El parabrisas se partió con un piedrazo, sin otro vehículo en la escena.",
)


def construir_lote(
    catalogo: Catalogo,
    semilla: int = SEMILLA,
) -> tuple[list[Poliza], list[Denuncia]]:
    rng = random.Random(semilla)
    usados: set[str] = set(_RESERVADOS)
    polizas = [_poliza(rng, usados, indice) for indice in range(30)]
    por_numero = {poliza.numero: poliza for poliza in polizas}
    denuncias = [
        _denuncia_vencida(catalogo, polizas[0]),
        _denuncia_fechas(catalogo, polizas[1]),
        _denuncia_patente(catalogo, polizas[2]),
        _denuncia_vacia(catalogo, polizas[3]),
        _denuncia_ilegible(catalogo, polizas[4]),
    ]
    for indice in range(11):
        denuncias.append(
            _comun(rng, usados, catalogo, polizas, indice, completa=True),
        )
    for indice in range(24):
        denuncias.append(
            _comun(rng, usados, catalogo, polizas, indice, completa=False),
        )
    # DEMO: se agrega después del azar, con la misma semilla para el resto.
    # Sirve para contar un robo a los dos días de contratar. No suma denuncias:
    # el corte sigue en 14 y 26.
    polizas.append(_poliza_senales())
    por_numero[POLIZA_SENALES] = polizas[-1]
    _verificar(denuncias, por_numero, catalogo)
    return polizas, denuncias


def _poliza(rng: random.Random, usados: set[str], indice: int) -> Poliza:
    if indice == 0:
        numero = POLIZA_VENCIDA
        desde = date(2024, 1, 15)
        hasta = date(2025, 12, 31)
    else:
        numero = _nuevo_id(rng, "POL", usados)
        desde = date(2026, 1, 1)
        hasta = date(2026, 12, 31)
    cobertura = _COBERTURAS[indice % len(_COBERTURAS)]
    return Poliza(
        numero=numero,
        titular=f"Titular ficticio {indice + 1:02d}",
        vigencia_desde=_fmt(desde, indice),
        vigencia_hasta=_fmt(hasta, indice + 1),
        patente=_patente(indice),
        cobertura=cobertura,
    )


def _poliza_senales() -> Poliza:
    return Poliza(
        numero=POLIZA_SENALES,
        titular="Titular ficticio 31",
        vigencia_desde="2026-04-01",
        vigencia_hasta="2027-03-31",
        patente="QQ 880 ZZ",
        cobertura="todo riesgo",
    )


def _patente(indice: int) -> str:
    numero = f"{indice:03d}"
    if indice == 2:
        return "QQ 002 ZZ"
    if indice == 5:
        return "QQQ 105"
    estilo = indice % 4
    if estilo == 0:
        return f"QQ {numero} ZZ"
    if estilo == 1:
        return f"qq{numero}zz"
    if estilo == 2:
        return f"QQ{numero}ZZ"
    return f"QQ-{numero}-ZZ"


def _fmt(valor: date, estilo: int) -> str:
    resto = estilo % 4
    if resto == 0:
        return valor.isoformat()
    if resto == 1:
        return valor.strftime("%d/%m/%Y")
    if resto == 2:
        return valor.strftime("%d-%m-%Y")
    return valor.strftime("%Y/%m/%d")


def _documentos(catalogo: Catalogo, codigo_tipo: str, fecha: str) -> list[Documento]:
    return [
        Documento(nombre=f"{doc.codigo}-demo.pdf", tipo=doc.codigo, fecha=fecha)
        for doc in catalogo.tipos[codigo_tipo].documentos
    ]


def _denuncia_vencida(catalogo: Catalogo, poliza: Poliza) -> Denuncia:
    return Denuncia(
        id=ID_POLIZA_VENCIDA,
        poliza_id=poliza.numero,
        fecha_siniestro="10/03/2026",
        fecha_denuncia="2026-03-12",
        tipo="robo_total",
        relato=_RELATOS[0],
        documentos=_documentos(catalogo, "robo_total", "2026-03-12"),
    )


def _denuncia_fechas(catalogo: Catalogo, poliza: Poliza) -> Denuncia:
    return Denuncia(
        id=ID_FECHAS_INVERTIDAS,
        poliza_id=poliza.numero,
        fecha_siniestro="20-08-2026",
        fecha_denuncia="01/08/2026",
        tipo="choque_sin_tercero",
        relato=_RELATOS[1],
        documentos=_documentos(catalogo, "choque_sin_tercero", "01/08/2026"),
    )


def _denuncia_patente(catalogo: Catalogo, poliza: Poliza) -> Denuncia:
    return Denuncia(
        id=ID_PATENTE_REPETIDA,
        poliza_id=poliza.numero,
        fecha_siniestro="2026-06-04",
        fecha_denuncia="2026/06/05",
        tipo="choque_con_tercero",
        relato=_RELATOS[3],
        tercero=Tercero(nombre="Tercero ficticio 02", patente="qq002zz"),
        documentos=_documentos(catalogo, "choque_con_tercero", "2026-06-05"),
    )


def _denuncia_vacia(catalogo: Catalogo, poliza: Poliza) -> Denuncia:
    documentos = _documentos(catalogo, "granizo", "2026-05-03")
    for indice, documento in enumerate(documentos):
        if documento.tipo == "fotos_danos":
            documentos[indice] = documento.model_copy(update={"nombre": "", "fecha": ""})
    return Denuncia(
        id=ID_DOCUMENTO_VACIO,
        poliza_id=poliza.numero,
        fecha_siniestro="02/05/2026",
        fecha_denuncia="03/05/2026",
        tipo="granizo",
        relato=_RELATOS[2],
        documentos=documentos,
    )


def _denuncia_ilegible(catalogo: Catalogo, poliza: Poliza) -> Denuncia:
    return Denuncia(
        id=ID_FECHA_ILEGIBLE,
        poliza_id=poliza.numero,
        fecha_siniestro="32/13/2026",
        fecha_denuncia="2026-05-02",
        tipo="choque_sin_tercero",
        relato=_RELATOS[5],
        documentos=_documentos(catalogo, "choque_sin_tercero", "2026-05-02"),
    )


def _comun(
    rng: random.Random,
    usados: set[str],
    catalogo: Catalogo,
    polizas: list[Poliza],
    indice: int,
    *,
    completa: bool,
) -> Denuncia:
    if completa:
        codigo_tipo = _TIPOS[indice % len(_TIPOS)]
        defecto = ""
    elif indice % 3 == 2:
        codigo_tipo = "choque_con_tercero"
        defecto = "patente"
    elif indice % 3 == 1:
        codigo_tipo = _TIPOS[indice % len(_TIPOS)]
        defecto = "relato"
    else:
        codigo_tipo = _TIPOS[indice % len(_TIPOS)]
        defecto = "documento"
    poliza = polizas[1 + (indice % (len(polizas) - 1))]
    siniestro = date(2026, 3, 1) + timedelta(days=(indice * 11) % 200)
    if siniestro > FECHA_REFERENCIA:
        siniestro = date(2026, 9, 1)
    aviso = siniestro + timedelta(days=indice % 5)
    fecha_aviso = _fmt(aviso, indice)
    documentos = _documentos(catalogo, codigo_tipo, fecha_aviso)
    relato = _RELATOS[indice % len(_RELATOS)]
    tercero = _tercero(codigo_tipo, indice)
    if defecto == "relato":
        relato = ""
    elif defecto == "documento":
        documentos = documentos[:-1]
    elif defecto == "patente" and tercero is not None:
        tercero = tercero.model_copy(update={"patente": ""})
    return Denuncia(
        id=_nuevo_id(rng, "DEN", usados),
        poliza_id=poliza.numero,
        fecha_siniestro=_fmt(siniestro, indice + 1),
        fecha_denuncia=fecha_aviso,
        tipo=codigo_tipo,
        relato=relato,
        tercero=tercero,
        documentos=documentos,
    )


def _tercero(codigo_tipo: str, indice: int) -> Tercero | None:
    if codigo_tipo != "choque_con_tercero":
        return None
    numero = indice + 40
    patente = f"RR {numero:03d} ZZ" if indice % 2 == 0 else f"rr{numero:03d}zz"
    return Tercero(nombre=f"Tercero ficticio {numero:02d}", patente=patente)


def _nuevo_id(rng: random.Random, prefijo: str, usados: set[str]) -> str:
    while True:
        cuerpo = "".join(rng.choice(_ALFABETO) for _ in range(5))
        candidato = f"{prefijo}-{cuerpo}"
        if candidato not in usados:
            usados.add(candidato)
            return candidato


def _verificar(
    denuncias: list[Denuncia],
    polizas: dict[str, Poliza],
    catalogo: Catalogo,
) -> None:
    if len(denuncias) != 40:
        raise ValueError(f"El lote tiene {len(denuncias)} denuncias.")
    resultados = [
        revisar_denuncia(denuncia, polizas.get(denuncia.poliza_id), catalogo, registrar=False)
        for denuncia in denuncias
    ]
    completas = sum(1 for resultado in resultados if resultado.estado == "completa")
    incompletas = len(resultados) - completas
    if (completas, incompletas) != (14, 26):
        raise ValueError(f"El lote quedó en {completas} completas y {incompletas} incompletas.")
    por_id = {resultado.id_denuncia: resultado for resultado in resultados}
    _esperar(por_id[ID_DOCUMENTO_VACIO].estado, "incompleta", ID_DOCUMENTO_VACIO)
    _esperar(por_id[ID_FECHAS_INVERTIDAS].estado, "completa", ID_FECHAS_INVERTIDAS)
    _esperar(por_id[ID_POLIZA_VENCIDA].estado, "completa", ID_POLIZA_VENCIDA)
    _esperar(por_id[ID_PATENTE_REPETIDA].estado, "completa", ID_PATENTE_REPETIDA)
    _esperar(por_id[ID_FECHA_ILEGIBLE].estado, "incompleta", ID_FECHA_ILEGIBLE)
    codigos = {
        ID_DOCUMENTO_VACIO: "fotos_danos",
        ID_FECHAS_INVERTIDAS: "fechas_invertidas",
        ID_POLIZA_VENCIDA: "poliza_fuera_de_vigencia",
        ID_PATENTE_REPETIDA: "patente_repetida",
        ID_FECHA_ILEGIBLE: "fecha_siniestro_ilegible",
    }
    for identificador, codigo in codigos.items():
        resultado = por_id[identificador]
        hallados = [item.codigo for item in resultado.faltantes]
        hallados.extend(item.codigo for item in resultado.alertas)
        if codigo not in hallados:
            raise ValueError(f"{identificador} no trae {codigo}.")


def _esperar(actual: str, esperado: str, identificador: str) -> None:
    if actual != esperado:
        raise ValueError(f"{identificador} quedó {actual} y debía quedar {esperado}.")
