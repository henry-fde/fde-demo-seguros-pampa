"""Denuncia guiada por el chat. Reusa la pre-validación y no decide la cobertura."""

import re
import secrets
import unicodedata
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Literal

from pampa.almacen import Almacen, cargar_almacen
from pampa.catalogo import cargar_campos_crm, cargar_catalogo
from pampa.config import Ajustes
from pampa.enmascarar import enmascarar_legajo_tool
from pampa.fotos import (
    AlmacenFotos,
    FotoInvalida,
    ajustar_legajo_tool,
    almacen_de,
    enlace,
    reservar,
)
from pampa.modelos import (
    Alerta,
    CamposCrm,
    Catalogo,
    Denuncia,
    Documento,
    DocumentoCargado,
    DocumentoPendiente,
    Faltante,
    FaltanteGuiado,
    PedidoGuiado,
    Poliza,
    ResultadoGuiado,
    Tercero,
    ValorLegajo,
)
from pampa.normalizar import leer_fecha_dicha, normalizar_fecha, normalizar_patente
from pampa.registro import logger_pampa
from pampa.revisar import revisar_denuncia
from pampa.senales import calcular_senales

_log = logger_pampa("guiar")

# America/Argentina/Buenos_Aires es UTC-3 todo el año desde 2009.
ZONA_CASO = timezone(timedelta(hours=-3))
_ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
_POLIZA_AUSENTE = "POL-AUSEN"
_PATRON_POLIZA = re.compile(r"POL-[A-Za-z0-9]{5}")
_PATRON_PATENTE = re.compile(r"^(?:[A-Z]{3}\d{3}|[A-Z]{2}\d{3}[A-Z]{2})$")
_TROZO_PATENTE = re.compile(r"[A-Za-z]{2,3}[\s-]*\d{3}(?:[\s-]*[A-Za-z]{2})?")

# Textos que no cuentan como dato. «no sé» queda en «no se» al plegar.
VALORES_AUSENTES = frozenset(
    {
        "",
        "desconocido",
        "desconocida",
        "no sabe",
        "no se",
        "no lo sabe",
        "no lo se",
        "ninguno",
        "ninguna",
        "sin dato",
        "sin datos",
    }
)

# DEMO: el siguiente paso siempre es una persona. No es un veredicto.
# Para rehacerlo en vivo, cambia esta frase. No la conviertas en una aprobación.
SIGUIENTE_PASO = (
    "Deriva la denuncia a un liquidador. Esa persona revisa el legajo y toma la decisión."
)

_PREGUNTAS = {
    "poliza": "¿Me das el número de póliza o la patente del auto?",
    "fecha_siniestro": "¿En qué fecha ocurrió?",
    "anio_siniestro": "¿De qué año fue?",
    "fecha_ambigua": (
        "Esa fecha se puede leer de más de una forma. ¿Me la das con el día, el mes y el año?"
    ),
    "fecha_invalida": ("Esa fecha no se entiende. ¿Me la das con el día, el mes y el año?"),
    "fecha_denuncia": "¿Qué día estás haciendo esta denuncia?",
    "tipo": "¿Fue un choque, un robo, granizo o se rompieron los cristales?",
    "relato": "¿Me cuentas en pocas palabras qué pasó?",
    "nombre_tercero": "¿Cómo se llama la otra persona?",
    "patente_tercero": "¿Cuál es la patente del otro vehículo?",
}

_NOMBRES_LEGIBLES = {
    "CLM_ID": "identificador_de_la_denuncia",
    "POL_ID": "numero_de_poliza",
    "FEC_SIN": "fecha_del_siniestro",
    "FEC_DEN": "fecha_de_la_denuncia",
    "TIP_SIN": "tipo_de_siniestro",
    "PAT_VEH": "patente_del_vehiculo",
    "RELATO": "relato",
    "TER_NOM": "nombre_del_tercero",
    "TER_PAT": "patente_del_tercero",
    "DOC_ADJ": "documentos",
    "EST_LEG": "estado_del_legajo",
}

FormatoLegajo = Literal["generico", "crm"]


@dataclass(frozen=True)
class _DocDeclarado:
    tipo: str
    # None: pendiente de carga. str, aunque esté vacía: el CRM la ve como cargado.
    referencia: str | None = None


@dataclass(frozen=True)
class _Lectura:
    poliza: Poliza | None
    alertas: tuple[Alerta, ...]
    tipo: str
    fecha: str
    relato: str
    tercero: Tercero | None
    documentos: tuple[_DocDeclarado, ...]
    formato: FormatoLegajo
    motivo_fecha: str


def guiar_denuncia(
    directorio: Path,
    pedido: PedidoGuiado,
    cfg: Ajustes | None = None,
) -> ResultadoGuiado:
    catalogo, campos, almacen = _fuentes(directorio)
    return _para_faro(_armar(pedido, catalogo, campos, almacen, directorio, cfg), directorio, cfg)


def preparar_registro(
    directorio: Path,
    pedido: PedidoGuiado,
    cfg: Ajustes | None = None,
) -> tuple[ResultadoGuiado, dict[str, Any] | None]:
    """Arma la respuesta y, si hay legajo, el cuerpo con nombres del CRM. Un solo id."""
    catalogo, campos, almacen = _fuentes(directorio)
    lectura = _leer(pedido, catalogo, almacen)
    denuncia = _denuncia_sintetica(lectura)
    resultado = _cerrar(lectura, denuncia, catalogo, campos, almacen, directorio, cfg)
    if resultado.legajo is None or lectura.poliza is None:
        return resultado, None
    cuerpo = _legajo(
        replace(lectura, formato="crm"),
        denuncia,
        lectura.poliza,
        _estado_en_legajo(resultado.legajo),
        campos,
    )
    return _para_faro(resultado, directorio, cfg), serializar_legajo(cuerpo)


def serializar_legajo(legajo: dict[str, ValorLegajo]) -> dict[str, Any]:
    salida: dict[str, Any] = {}
    for clave, valor in legajo.items():
        if isinstance(valor, str):
            salida[clave] = valor
        else:
            salida[clave] = [item.model_dump() for item in valor]
    return salida


def comparar_legajos(
    directorio: Path, pedido: PedidoGuiado
) -> tuple[ResultadoGuiado, ResultadoGuiado]:
    """Mismo caso en genérico y en CRM. Un solo identificador, sin secreto."""
    catalogo, campos, almacen = _fuentes(directorio)
    # El archivo puede traer cualquier formato: la comparación usa los dos válidos.
    base = pedido.model_copy(update={"formato_legajo": "generico"})
    lectura = _leer(base, catalogo, almacen)
    denuncia = _denuncia_sintetica(lectura)
    generico = _cerrar(lectura, denuncia, catalogo, campos, almacen, directorio, None)
    crm = _cerrar(
        replace(lectura, formato="crm"),
        denuncia,
        catalogo,
        campos,
        almacen,
        directorio,
        None,
    )
    return generico, crm


def _siguiente_paso(
    faltantes: list[FaltanteGuiado],
    lectura: _Lectura,
    directorio: Path,
    cfg: Ajustes | None,
) -> str:
    if not _pide_fotos(faltantes, lectura):
        return SIGUIENTE_PASO
    extra = (
        " Si todavía faltan las fotos de los daños, pide que las suba en el canal "
        "de Seguros Pampa. No aceptes un archivo por el chat."
    )
    if cfg is None or not cfg.foto_firma:
        return SIGUIENTE_PASO + extra
    try:
        almacen: AlmacenFotos = almacen_de(cfg, directorio)
        foto_id = reservar(almacen)
        url = enlace(almacen, foto_id, "subir")
    except FotoInvalida:
        return SIGUIENTE_PASO + extra
    return (
        SIGUIENTE_PASO
        + extra
        + f" El enlace de subida es {url}. Vence pronto y no sirve para ver las fotos."
        + f" La referencia es {foto_id}."
    )


def _pide_fotos(faltantes: list[FaltanteGuiado], lectura: _Lectura) -> bool:
    if any(item.codigo == "fotos_danos" for item in faltantes):
        return True
    return any(
        item.tipo == "fotos_danos" and item.referencia is None for item in lectura.documentos
    )


def _fuentes(directorio: Path) -> tuple[Catalogo, CamposCrm, Almacen]:
    return (
        cargar_catalogo(directorio / "documentos_por_tipo.yaml"),
        cargar_campos_crm(directorio / "campos_crm.yaml"),
        cargar_almacen(directorio),
    )


def _armar(
    pedido: PedidoGuiado,
    catalogo: Catalogo,
    campos: CamposCrm,
    almacen: Almacen,
    directorio: Path,
    cfg: Ajustes | None,
) -> ResultadoGuiado:
    lectura = _leer(pedido, catalogo, almacen)
    return _cerrar(
        lectura,
        _denuncia_sintetica(lectura),
        catalogo,
        campos,
        almacen,
        directorio,
        cfg,
    )


def _cerrar(
    lectura: _Lectura,
    denuncia: Denuncia,
    catalogo: Catalogo,
    campos: CamposCrm,
    almacen: Almacen,
    directorio: Path,
    cfg: Ajustes | None,
) -> ResultadoGuiado:
    revision = revisar_denuncia(denuncia, lectura.poliza, catalogo)
    alertas = [*revision.alertas, *lectura.alertas]
    faltantes = [_faltante_guiado(item, catalogo, denuncia.tipo) for item in revision.faltantes]
    if lectura.relato == "" and not any(item.codigo == "relato" for item in faltantes):
        faltantes.append(
            FaltanteGuiado(
                codigo="relato",
                descripcion="Falta el dato: Relato del hecho.",
                pregunta=_PREGUNTAS["relato"],
            )
        )
    faltantes, alertas = _ajustar_fecha(faltantes, alertas, lectura.motivo_fecha)
    estado: Literal["incompleta", "lista_para_revision"] = (
        "incompleta" if faltantes else "lista_para_revision"
    )
    legajo = None
    if estado == "lista_para_revision" and lectura.poliza is not None:
        legajo = _legajo(lectura, denuncia, lectura.poliza, revision.estado, campos)
    # DEMO: las señales van fuera del legajo y fuera de los campos del CRM.
    # Cualquier cambio de ese contrato lo hace el partner. Para rehacerlo en vivo,
    # no metas estas claves en _legajo.
    # ponytail: [entregarlas por un canal de revisión cuando Fraude lo pida]
    senales = calcular_senales(denuncia, lectura.poliza, almacen.listar_denuncias())
    _log.info(
        "denuncia_guiada",
        extra={
            "contexto": {
                "estado": estado,
                "formato": lectura.formato,
                "faltantes": len(faltantes),
                "alertas": len(alertas),
                "con_legajo": legajo is not None,
                "senales": len(senales),
            }
        },
    )
    return ResultadoGuiado(
        estado=estado,
        faltantes=faltantes,
        alertas=alertas,
        legajo=legajo,
        senales_para_revision=senales,
        siguiente_paso=_siguiente_paso(faltantes, lectura, directorio, cfg),
    )


def _para_faro(
    resultado: ResultadoGuiado, directorio: Path, cfg: Ajustes | None
) -> ResultadoGuiado:
    if resultado.legajo is None:
        return resultado
    publicado = enmascarar_legajo_tool(resultado.legajo)
    if cfg is not None:
        publicado = ajustar_legajo_tool(publicado, almacen_de(cfg, directorio))
    return resultado.model_copy(update={"legajo": publicado})


def _leer(pedido: PedidoGuiado, catalogo: Catalogo, almacen: Almacen) -> _Lectura:
    # DEMO: el constructor solo acepta textos planos y obligatorios.
    # poliza_o_patente junta el número y la patente; los documentos van
    # separados por coma. Para rehacerlo en vivo, cambia esta lectura.
    # No agregues listas ni objetos al cuerpo.
    poliza, alertas_poliza = _resolver_poliza(pedido.poliza_o_patente, almacen)
    formato, alerta_formato = _formato(pedido.formato_legajo)
    alertas = alertas_poliza
    if alerta_formato is not None:
        alertas = (*alertas, alerta_formato)
    tipo = _tipo(pedido.tipo_siniestro, catalogo)
    fecha, motivo_fecha = _fecha_siniestro(pedido.fecha_siniestro)
    return _Lectura(
        poliza=poliza,
        alertas=alertas,
        tipo=tipo if tipo is not None else "sin_tipo",
        fecha=fecha,
        relato="" if _ausente(pedido.relato) else pedido.relato,
        tercero=_tercero(pedido.tercero),
        documentos=tuple(_documentos(pedido.documentos_declarados, catalogo)),
        formato=formato,
        motivo_fecha=motivo_fecha,
    )


def hoy_del_caso(momento: datetime | None = None) -> date:
    if momento is None:
        momento = datetime.now(ZONA_CASO)
    elif momento.tzinfo is None:
        momento = momento.replace(tzinfo=UTC)
    return momento.astimezone(ZONA_CASO).date()


def _fecha_siniestro(valor: str) -> tuple[str, str]:
    if _ausente(valor):
        return "sin-fecha", "ausente"
    leida = leer_fecha_dicha(valor, hoy_del_caso())
    if leida.motivo == "ok" and leida.fecha is not None:
        return leida.fecha.isoformat(), "ok"
    return "sin-fecha", leida.motivo


def _ajustar_fecha(
    faltantes: list[FaltanteGuiado],
    alertas: list[Alerta],
    motivo: str,
) -> tuple[list[FaltanteGuiado], list[Alerta]]:
    if motivo in {"ok", "ausente"}:
        return faltantes, alertas
    if motivo == "falta_anio":
        return (
            [
                *[item for item in faltantes if item.codigo != "fecha_siniestro"],
                FaltanteGuiado(
                    codigo="anio_siniestro",
                    descripcion="Falta el año de la fecha del siniestro.",
                    pregunta=_PREGUNTAS["anio_siniestro"],
                ),
            ],
            [item for item in alertas if item.codigo != "fecha_siniestro_ilegible"],
        )
    codigo_pregunta = "fecha_ambigua" if motivo == "ambigua" else "fecha_invalida"
    return (
        [
            FaltanteGuiado(
                codigo="fecha_siniestro",
                descripcion=_PREGUNTAS[codigo_pregunta],
                pregunta=_PREGUNTAS[codigo_pregunta],
            ),
            *[item for item in faltantes if item.codigo != "fecha_siniestro"],
        ],
        alertas,
    )


def _resolver_poliza(texto: str, almacen: Almacen) -> tuple[Poliza | None, tuple[Alerta, ...]]:
    if _ausente(texto):
        return None, ()
    hallada = _PATRON_POLIZA.search(texto)
    if hallada is not None:
        return almacen.polizas.get(hallada.group(0).upper()), ()
    clave = normalizar_patente(texto)
    coincidencias = [
        poliza for poliza in almacen.listar_polizas() if normalizar_patente(poliza.patente) == clave
    ]
    if len(coincidencias) == 1:
        return coincidencias[0], ()
    if len(coincidencias) > 1:
        return None, (
            Alerta(
                codigo="patente_ambigua",
                descripcion="Hay más de una póliza con esa patente. Hace falta el número.",
            ),
        )
    return None, ()


def _tipo(valor: str, catalogo: Catalogo) -> str | None:
    if _ausente(valor):
        return None
    clave = _plegar(valor).replace(" ", "_")
    if clave in catalogo.tipos:
        return clave
    for codigo, info in catalogo.tipos.items():
        if _plegar(info.nombre).replace(" ", "_") == clave:
            return codigo
    return None


def _formato(valor: str) -> tuple[FormatoLegajo, Alerta | None]:
    texto = _plegar(valor)
    if texto == "crm":
        return "crm", None
    if texto == "generico":
        return "generico", None
    return "generico", Alerta(
        codigo="formato_legajo",
        descripcion="El formato del legajo no se reconoció. Se usa el genérico.",
    )


def _documentos(valor: str, catalogo: Catalogo) -> list[_DocDeclarado]:
    if _ausente(valor):
        return []
    indice = _indice_documentos(catalogo)
    vistos: dict[str, _DocDeclarado] = {}
    for parte in valor.split(","):
        bruto = parte.strip()
        if not bruto or _ausente(bruto):
            continue
        tipo_bruto, separador, ref_bruta = bruto.partition(":")
        clave = _plegar(tipo_bruto).replace(" ", "_")
        codigo = indice.get(clave) or indice.get(_plegar(tipo_bruto))
        if codigo is None or codigo in vistos:
            continue
        # DEMO: solo las fotos pasan a cargado, y solo si el texto trae referencia.
        # El resto sigue pendiente. Para rehacerlo en vivo, quita el sufijo :FOTO-.
        referencia = ref_bruta.strip() if separador and codigo == "fotos_danos" else None
        vistos[codigo] = _DocDeclarado(codigo, referencia)
    return list(vistos.values())


def _indice_documentos(catalogo: Catalogo) -> dict[str, str]:
    indice: dict[str, str] = {}
    for info in catalogo.tipos.values():
        for documento in info.documentos:
            indice[documento.codigo] = documento.codigo
            indice[_plegar(documento.nombre)] = documento.codigo
            indice[_plegar(documento.nombre).replace(" ", "_")] = documento.codigo
    return indice


def _tercero(valor: str) -> Tercero | None:
    if _ausente(valor):
        return None
    for candidato in _TROZO_PATENTE.finditer(valor):
        norma = normalizar_patente(candidato.group(0))
        if not _PATRON_PATENTE.match(norma):
            continue
        inicio, fin = candidato.span()
        nombre = f"{valor[:inicio]} {valor[fin:]}"
        nombre = re.sub(r"\bpatente\b", " ", nombre, flags=re.IGNORECASE)
        nombre = re.sub(r"\s+", " ", nombre).strip(" ,;:-")
        return Tercero(nombre=nombre, patente=norma)
    return Tercero(nombre=valor.strip(), patente="")


def _denuncia_sintetica(lectura: _Lectura) -> Denuncia:
    poliza_id = lectura.poliza.numero if lectura.poliza is not None else _POLIZA_AUSENTE
    documentos = [
        Documento(nombre="declarado", tipo=declarado.tipo, fecha="")
        for declarado in lectura.documentos
    ]
    return Denuncia(
        id=_nuevo_id(),
        poliza_id=poliza_id,
        fecha_siniestro=lectura.fecha,
        fecha_denuncia=hoy_del_caso().isoformat(),
        tipo=lectura.tipo,
        relato=lectura.relato,
        tercero=lectura.tercero,
        documentos=documentos,
    )


def _faltante_guiado(faltante: Faltante, catalogo: Catalogo, tipo: str) -> FaltanteGuiado:
    return FaltanteGuiado(
        codigo=faltante.codigo,
        descripcion=faltante.descripcion,
        pregunta=_pregunta(faltante, catalogo, tipo),
    )


def _pregunta(faltante: Faltante, catalogo: Catalogo, tipo: str) -> str:
    conocida = _PREGUNTAS.get(faltante.codigo)
    if conocida is not None:
        return conocida
    info = catalogo.tipos.get(tipo)
    if info is not None and faltante.clase == "documento":
        for documento in info.documentos:
            if documento.codigo == faltante.codigo:
                return f"¿Tienes {documento.nombre}? Dime si lo tienes a mano."
    return "¿Me das este dato para seguir con la denuncia?"


def _legajo(
    lectura: _Lectura,
    denuncia: Denuncia,
    poliza: Poliza,
    estado_legajo: str,
    campos: CamposCrm,
) -> dict[str, ValorLegajo]:
    # DEMO: formato_legajo "crm" copia los nombres internos de data/campos_crm.yaml.
    # "generico" usa nombres legibles. Para rehacerlo en vivo, cambia formato_legajo.
    # DEMO: sin referencia, el documento queda pendiente de carga.
    # fotos_danos:FOTO-XXXXX queda cargado con esa referencia. No inventes una.
    fecha = normalizar_fecha(denuncia.fecha_siniestro)
    tercero = lectura.tercero
    documentos: list[DocumentoPendiente | DocumentoCargado] = []
    for declarado in lectura.documentos:
        if declarado.referencia is None:
            documentos.append(DocumentoPendiente(tipo=declarado.tipo))
        else:
            documentos.append(
                DocumentoCargado(tipo=declarado.tipo, referencia=declarado.referencia)
            )
    valores: dict[str, ValorLegajo] = {
        "CLM_ID": denuncia.id,
        "POL_ID": poliza.numero,
        "FEC_SIN": fecha.isoformat() if fecha is not None else denuncia.fecha_siniestro,
        "FEC_DEN": denuncia.fecha_denuncia,
        "TIP_SIN": denuncia.tipo,
        "PAT_VEH": normalizar_patente(poliza.patente),
        "RELATO": denuncia.relato.strip(),
        "TER_NOM": tercero.nombre.strip() if tercero is not None else "",
        "TER_PAT": tercero.patente if tercero is not None else "",
        "DOC_ADJ": documentos,
        "EST_LEG": estado_legajo,
    }
    salida: dict[str, ValorLegajo] = {}
    for campo in campos.campos:
        clave = (
            campo.nombre_interno
            if lectura.formato == "crm"
            else _NOMBRES_LEGIBLES[campo.nombre_interno]
        )
        salida[clave] = valores[campo.nombre_interno]
    return salida


def _estado_en_legajo(legajo: dict[str, ValorLegajo]) -> str:
    for clave in ("EST_LEG", "estado_del_legajo"):
        valor = legajo.get(clave)
        if isinstance(valor, str):
            return valor
    return "completa"


def _ausente(valor: str) -> bool:
    return _plegar(valor) in VALORES_AUSENTES


def _plegar(valor: str) -> str:
    base = unicodedata.normalize("NFD", valor.strip().lower())
    sin_tilde = "".join(letra for letra in base if unicodedata.category(letra) != "Mn")
    return re.sub(r"\s+", " ", sin_tilde)


def _nuevo_id() -> str:
    cuerpo = "".join(secrets.choice(_ALFABETO) for _ in range(5))
    return f"DEN-{cuerpo}"
