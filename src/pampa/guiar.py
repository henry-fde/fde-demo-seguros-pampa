"""Denuncia guiada por el chat. Reusa la pre-validación y no decide la cobertura."""

import secrets
from datetime import date
from pathlib import Path
from typing import Literal

from pampa.almacen import Almacen, cargar_almacen
from pampa.catalogo import cargar_campos_crm, cargar_catalogo
from pampa.modelos import (
    Alerta,
    CamposCrm,
    Catalogo,
    Denuncia,
    Documento,
    DocumentoPendiente,
    Faltante,
    FaltanteGuiado,
    PedidoGuiado,
    Poliza,
    ResultadoGuiado,
    ValorLegajo,
)
from pampa.normalizar import normalizar_fecha, normalizar_patente
from pampa.registro import logger_pampa
from pampa.revisar import revisar_denuncia

_log = logger_pampa("guiar")

_ALFABETO = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
_POLIZA_AUSENTE = "POL-AUSEN"

# DEMO: el siguiente paso siempre es una persona. No es un veredicto.
# Para rehacerlo en vivo, cambia esta frase. No la conviertas en una aprobación.
SIGUIENTE_PASO = (
    "Deriva la denuncia a un liquidador. Esa persona revisa el legajo y toma la decisión."
)

_PREGUNTAS = {
    "poliza": "¿Me das el número de póliza o la patente del auto?",
    "fecha_siniestro": "¿En qué fecha ocurrió?",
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


def guiar_denuncia(directorio: Path, pedido: PedidoGuiado) -> ResultadoGuiado:
    catalogo = cargar_catalogo(directorio / "documentos_por_tipo.yaml")
    campos = cargar_campos_crm(directorio / "campos_crm.yaml")
    almacen = cargar_almacen(directorio)
    return _armar(pedido, catalogo, campos, almacen)


def _armar(
    pedido: PedidoGuiado,
    catalogo: Catalogo,
    campos: CamposCrm,
    almacen: Almacen,
) -> ResultadoGuiado:
    poliza, alertas_extra = _resolver_poliza(pedido, almacen)
    denuncia = _denuncia_sintetica(pedido, poliza)
    revision = revisar_denuncia(denuncia, poliza, catalogo)
    alertas = [*revision.alertas, *alertas_extra]
    faltantes = [_faltante_guiado(item, catalogo, denuncia.tipo) for item in revision.faltantes]
    estado: Literal["incompleta", "lista_para_revision"] = (
        "incompleta" if faltantes else "lista_para_revision"
    )
    legajo = None
    if estado == "lista_para_revision" and poliza is not None:
        legajo = _legajo(pedido, denuncia, poliza, revision.estado, campos)
    _log.info(
        "denuncia_guiada",
        extra={
            "contexto": {
                "estado": estado,
                "formato": pedido.formato_legajo,
                "faltantes": len(faltantes),
                "alertas": len(alertas),
                "con_legajo": legajo is not None,
            }
        },
    )
    return ResultadoGuiado(
        estado=estado,
        faltantes=faltantes,
        alertas=alertas,
        legajo=legajo,
        siguiente_paso=SIGUIENTE_PASO,
    )


def _resolver_poliza(pedido: PedidoGuiado, almacen: Almacen) -> tuple[Poliza | None, list[Alerta]]:
    if pedido.numero_poliza is not None:
        poliza = almacen.polizas.get(pedido.numero_poliza)
        alertas: list[Alerta] = []
        if (
            poliza is not None
            and pedido.patente.strip()
            and normalizar_patente(pedido.patente) != normalizar_patente(poliza.patente)
        ):
            alertas.append(
                Alerta(
                    codigo="patente_distinta",
                    descripcion="La patente indicada no coincide con la de la póliza.",
                )
            )
        return poliza, alertas
    coincidencias = [
        poliza
        for poliza in almacen.listar_polizas()
        if normalizar_patente(poliza.patente) == normalizar_patente(pedido.patente)
    ]
    if len(coincidencias) == 1:
        return coincidencias[0], []
    if len(coincidencias) > 1:
        return None, [
            Alerta(
                codigo="patente_ambigua",
                descripcion="Hay más de una póliza con esa patente. Hace falta el número.",
            )
        ]
    return None, []


def _denuncia_sintetica(pedido: PedidoGuiado, poliza: Poliza | None) -> Denuncia:
    documentos = [
        Documento(nombre="declarado", tipo=item.tipo, fecha="")
        for item in pedido.documentos_declarados
    ]
    return Denuncia(
        id=_nuevo_id(),
        poliza_id=poliza.numero if poliza is not None else _POLIZA_AUSENTE,
        fecha_siniestro=pedido.fecha_siniestro.strip() or "sin-fecha",
        fecha_denuncia=date.today().isoformat(),
        tipo=pedido.tipo_siniestro.strip() or "sin_tipo",
        relato=pedido.relato,
        tercero=pedido.tercero,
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
    pedido: PedidoGuiado,
    denuncia: Denuncia,
    poliza: Poliza,
    estado_legajo: str,
    campos: CamposCrm,
) -> dict[str, ValorLegajo]:
    # DEMO: formato_legajo "crm" copia los nombres internos de data/campos_crm.yaml.
    # "generico" usa nombres legibles. Para rehacerlo en vivo, cambia formato_legajo.
    # DEMO: el chat no recibe archivos. Lo declarado queda pendiente de carga.
    # Para rehacerlo en vivo, cambia la carga de estos documentos.
    fecha = normalizar_fecha(denuncia.fecha_siniestro)
    tercero = pedido.tercero
    documentos = [DocumentoPendiente(tipo=item.tipo) for item in pedido.documentos_declarados]
    valores: dict[str, ValorLegajo] = {
        "CLM_ID": denuncia.id,
        "POL_ID": poliza.numero,
        "FEC_SIN": fecha.isoformat() if fecha is not None else denuncia.fecha_siniestro,
        "FEC_DEN": denuncia.fecha_denuncia,
        "TIP_SIN": denuncia.tipo,
        "PAT_VEH": normalizar_patente(poliza.patente),
        "RELATO": denuncia.relato.strip(),
        "TER_NOM": tercero.nombre.strip() if tercero is not None else "",
        "TER_PAT": normalizar_patente(tercero.patente) if tercero is not None else "",
        "DOC_ADJ": documentos,
        "EST_LEG": estado_legajo,
    }
    salida: dict[str, ValorLegajo] = {}
    for campo in campos.campos:
        clave = (
            campo.nombre_interno
            if pedido.formato_legajo == "crm"
            else _NOMBRES_LEGIBLES[campo.nombre_interno]
        )
        salida[clave] = valores[campo.nombre_interno]
    return salida


def _nuevo_id() -> str:
    cuerpo = "".join(secrets.choice(_ALFABETO) for _ in range(5))
    return f"DEN-{cuerpo}"
