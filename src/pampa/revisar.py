"""Núcleo de pre-validación. Completa o incompleta, nunca un veredicto."""

from typing import Literal

from pampa.modelos import Alerta, Catalogo, Denuncia, Faltante, Poliza, ResultadoRevision
from pampa.normalizar import normalizar_fecha, normalizar_patente
from pampa.registro import logger_pampa

_log = logger_pampa("revisar")

_DATOS_CONOCIDOS = {"relato", "nombre_tercero", "patente_tercero"}


# DEMO: un documento está presente solo si el nombre de archivo, ya sin
# espacios, no está vacío. La clave puede existir igual. Para rehacerlo en
# vivo, cambia documento_presente. El error de aceptar la clave vacía está
# en docs/demo-ho1.md, no en esta función.
# ponytail: [cuando haya archivos reales, validar tamaño y tipo MIME]
def documento_presente(nombre: str) -> bool:
    return bool(nombre.strip())


def revisar_denuncia(
    denuncia: Denuncia,
    poliza: Poliza | None,
    catalogo: Catalogo,
    *,
    registrar: bool = True,
) -> ResultadoRevision:
    faltantes: list[Faltante] = []
    alertas: list[Alerta] = []

    if poliza is None:
        faltantes.append(
            Faltante(
                clase="dato",
                codigo="poliza",
                descripcion="No se encontró la póliza en la muestra.",
            )
        )
        alertas.append(
            Alerta(
                codigo="poliza_ausente",
                descripcion="No se encontró la póliza en la muestra.",
            )
        )

    fecha_siniestro = normalizar_fecha(denuncia.fecha_siniestro)
    fecha_denuncia = normalizar_fecha(denuncia.fecha_denuncia)
    if fecha_siniestro is None:
        faltantes.append(
            Faltante(
                clase="dato",
                codigo="fecha_siniestro",
                descripcion="Falta una fecha de siniestro que se pueda leer.",
            )
        )
        alertas.append(
            Alerta(
                codigo="fecha_siniestro_ilegible",
                descripcion="La fecha del siniestro no se pudo leer.",
            )
        )
    if fecha_denuncia is None:
        faltantes.append(
            Faltante(
                clase="dato",
                codigo="fecha_denuncia",
                descripcion="Falta una fecha de denuncia que se pueda leer.",
            )
        )
        alertas.append(
            Alerta(
                codigo="fecha_denuncia_ilegible",
                descripcion="La fecha de la denuncia no se pudo leer.",
            )
        )
    if (
        fecha_siniestro is not None
        and fecha_denuncia is not None
        and fecha_siniestro > fecha_denuncia
    ):
        alertas.append(
            Alerta(
                codigo="fechas_invertidas",
                descripcion="La fecha del siniestro es posterior a la fecha de la denuncia.",
            )
        )

    tipo = catalogo.tipos.get(denuncia.tipo)
    if tipo is None:
        faltantes.append(
            Faltante(
                clase="dato",
                codigo="tipo",
                descripcion="El tipo de siniestro no está en el catálogo de autos.",
            )
        )
    else:
        for dato in tipo.datos:
            if not _dato_presente(denuncia, dato.codigo):
                faltantes.append(
                    Faltante(
                        clase="dato",
                        codigo=dato.codigo,
                        descripcion=f"Falta el dato: {dato.nombre}.",
                    )
                )
        presentes = {
            documento.tipo
            for documento in denuncia.documentos
            if documento_presente(documento.nombre)
        }
        for documento in tipo.documentos:
            if documento.codigo not in presentes:
                faltantes.append(
                    Faltante(
                        clase="documento",
                        codigo=documento.codigo,
                        descripcion=f"Falta el documento: {documento.nombre}.",
                    )
                )

    if poliza is not None and fecha_siniestro is not None:
        desde = normalizar_fecha(poliza.vigencia_desde)
        hasta = normalizar_fecha(poliza.vigencia_hasta)
        if desde is None or hasta is None:
            alertas.append(
                Alerta(
                    codigo="vigencia_ilegible",
                    descripcion="La vigencia de la póliza no se pudo leer.",
                )
            )
        elif not (desde <= fecha_siniestro <= hasta):
            alertas.append(
                Alerta(
                    codigo="poliza_fuera_de_vigencia",
                    descripcion="La póliza no estaba vigente en la fecha del siniestro.",
                )
            )

    if (
        poliza is not None
        and denuncia.tercero is not None
        and denuncia.tercero.patente.strip()
        and normalizar_patente(denuncia.tercero.patente) == normalizar_patente(poliza.patente)
    ):
        alertas.append(
            Alerta(
                codigo="patente_repetida",
                descripcion="La patente del tercero coincide con la del vehículo asegurado.",
            )
        )

    # DEMO: el estado solo puede ser completa o incompleta. Una alerta no lo
    # cambia y no es un veredicto. Para rehacerlo en vivo, cambia esta línea.
    # No agregues un estado de cobertura.
    estado: Literal["completa", "incompleta"] = "incompleta" if faltantes else "completa"
    resultado = ResultadoRevision(
        id_denuncia=denuncia.id,
        estado=estado,
        faltantes=faltantes,
        alertas=alertas,
    )
    if registrar:
        # DEMO: el log guarda el id, el estado y los conteos. No guarda relato,
        # nombres ni patentes. Para rehacerlo en vivo, no sumes esos campos
        # al contexto.
        # ponytail: [enriquecer con el id de request cuando el acceso deje la CLI]
        _log.info(
            "denuncia_revisada",
            extra={
                "contexto": {
                    "id_denuncia": denuncia.id,
                    "estado": estado,
                    "faltantes": len(faltantes),
                    "alertas": len(alertas),
                }
            },
        )
    return resultado


def _dato_presente(denuncia: Denuncia, codigo: str) -> bool:
    # ponytail: [registrar códigos nuevos del YAML sin ampliar esta función]
    if codigo not in _DATOS_CONOCIDOS:
        return False
    if codigo == "relato":
        return bool(denuncia.relato.strip())
    if codigo == "nombre_tercero":
        return bool(denuncia.tercero and denuncia.tercero.nombre.strip())
    return bool(denuncia.tercero and denuncia.tercero.patente.strip())
