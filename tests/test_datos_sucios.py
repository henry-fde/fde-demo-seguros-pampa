"""Los casos sucios de la muestra quedan como dice el guion."""

from pampa.almacen import cargar_almacen
from pampa.catalogo import cargar_catalogo
from pampa.generar import (
    ID_DOCUMENTO_VACIO,
    ID_FECHA_ILEGIBLE,
    ID_FECHAS_INVERTIDAS,
    ID_PATENTE_REPETIDA,
    ID_POLIZA_VENCIDA,
)
from pampa.modelos import Catalogo, ResultadoRevision
from pampa.revisar import revisar_denuncia
from tests.fabrica import DATOS, denuncia_completa, poliza_vigente


def test_documento_vacio_deja_la_denuncia_incompleta() -> None:
    catalogo = cargar_catalogo(DATOS / "documentos_por_tipo.yaml")
    almacen = cargar_almacen(DATOS)
    denuncia = almacen.denuncias[ID_DOCUMENTO_VACIO]
    fotos = next(documento for documento in denuncia.documentos if documento.tipo == "fotos_danos")
    assert fotos.nombre.strip() == ""
    resultado = revisar_denuncia(denuncia, almacen.polizas[denuncia.poliza_id], catalogo)
    assert resultado.estado == "incompleta"
    assert "fotos_danos" in [item.codigo for item in resultado.faltantes]


def test_la_clave_nombre_existe_aunque_el_valor_esta_vacio() -> None:
    """La condición incorrecta del guion daría por entregado este documento."""
    almacen = cargar_almacen(DATOS)
    denuncia = almacen.denuncias[ID_DOCUMENTO_VACIO]
    volcado = denuncia.model_dump()
    fotos = next(
        documento for documento in volcado["documentos"] if documento["tipo"] == "fotos_danos"
    )
    assert "nombre" in fotos
    assert fotos["nombre"] == ""


def test_fechas_invertidas_alertan_sin_cerrar_el_legajo() -> None:
    resultado = _revisar(ID_FECHAS_INVERTIDAS)
    assert resultado.estado == "completa"
    assert "fechas_invertidas" in [item.codigo for item in resultado.alertas]
    assert resultado.faltantes == []


def test_poliza_vencida_alerta_sin_veredicto() -> None:
    resultado = _revisar(ID_POLIZA_VENCIDA)
    assert resultado.estado == "completa"
    assert "poliza_fuera_de_vigencia" in [item.codigo for item in resultado.alertas]


def test_patente_del_tercero_igual_a_la_del_asegurado() -> None:
    resultado = _revisar(ID_PATENTE_REPETIDA)
    assert resultado.estado == "completa"
    assert "patente_repetida" in [item.codigo for item in resultado.alertas]


def test_fecha_ilegible_es_faltante() -> None:
    resultado = _revisar(ID_FECHA_ILEGIBLE)
    assert resultado.estado == "incompleta"
    assert "fecha_siniestro" in [item.codigo for item in resultado.faltantes]
    assert "fecha_siniestro_ilegible" in [item.codigo for item in resultado.alertas]


def test_el_mismo_dia_no_alerta(catalogo: Catalogo) -> None:
    denuncia = denuncia_completa(
        catalogo,
        fecha_siniestro="04/04/2026",
        fecha_denuncia="2026-04-04",
    )
    resultado = revisar_denuncia(denuncia, poliza_vigente(), catalogo, registrar=False)
    assert resultado.estado == "completa"
    assert resultado.alertas == []


def test_tipo_fuera_del_piloto_queda_incompleto(catalogo: Catalogo) -> None:
    denuncia = denuncia_completa(catalogo).model_copy(update={"tipo": "hogar_ficticio"})
    resultado = revisar_denuncia(denuncia, poliza_vigente(), catalogo, registrar=False)
    assert resultado.estado == "incompleta"
    assert "tipo" in [item.codigo for item in resultado.faltantes]


def _revisar(identificador: str) -> ResultadoRevision:
    catalogo = cargar_catalogo(DATOS / "documentos_por_tipo.yaml")
    almacen = cargar_almacen(DATOS)
    denuncia = almacen.denuncias[identificador]
    return revisar_denuncia(
        denuncia,
        almacen.polizas[denuncia.poliza_id],
        catalogo,
        registrar=False,
    )
