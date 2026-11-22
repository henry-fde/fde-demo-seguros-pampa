"""Señales para revisión humana. No cambian el estado ni dicen un veredicto."""

import json

from pampa.catalogo import cargar_campos_crm, cargar_catalogo
from pampa.generar import POLIZA_SENALES
from pampa.guiar import SIGUIENTE_PASO, guiar_denuncia
from pampa.modelos import Catalogo, Denuncia, PedidoGuiado, Tercero
from pampa.senales import (
    DIAS_CERCA_DEL_INICIO,
    DIAS_DENUNCIA_TARDIA,
    DIAS_POLIZA_NUEVA,
    MINIMO_DENUNCIAS_DE_LA_POLIZA,
    calcular_senales,
)
from tests.fabrica import DATOS, denuncia_completa, poliza_vigente

_PROHIBIDO_SENAL = ("fraude", "aprobada", "cubierta")


def _codigos(denuncia: Denuncia, **poliza: object) -> set[str]:
    senales = calcular_senales(denuncia, poliza_vigente(**poliza), [])
    texto = " ".join(f"{item.codigo} {item.descripcion} {item.dato}" for item in senales)
    for palabra in _PROHIBIDO_SENAL:
        assert palabra not in texto.lower()
    return {item.codigo for item in senales}


def test_denuncia_tardia() -> None:
    denuncia = denuncia_completa(
        _catalogo(),
        fecha_siniestro="2026-04-03",
        fecha_denuncia="2026-11-22",
    )
    assert "denuncia_tardia" in _codigos(denuncia)
    assert (DIAS_DENUNCIA_TARDIA) == 60


def test_siniestro_cerca_del_inicio() -> None:
    denuncia = denuncia_completa(_catalogo(), fecha_siniestro="2026-04-03")
    assert "siniestro_cerca_del_inicio" in _codigos(denuncia, vigencia_desde="2026-04-01")
    assert DIAS_CERCA_DEL_INICIO == 7


def test_patente_del_tercero_igual_a_la_del_asegurado() -> None:
    denuncia = denuncia_completa(_catalogo(), tipo="choque_con_tercero")
    denuncia = denuncia.model_copy(
        update={"tercero": Tercero(nombre="Tercero ficticio 99", patente="qq 099 zz")}
    )
    assert "patente_igual_a_la_del_asegurado" in _codigos(denuncia, patente="QQ 099 ZZ")


def test_varias_denuncias_de_la_misma_poliza() -> None:
    catalogo = _catalogo()
    una = denuncia_completa(catalogo)
    otra = denuncia_completa(catalogo, id="DEN-TEST2")
    senales = calcular_senales(una, poliza_vigente(), [una, otra])
    assert "varias_denuncias_de_la_poliza" in {item.codigo for item in senales}
    assert MINIMO_DENUNCIAS_DE_LA_POLIZA == 2


def test_robo_total_con_poliza_nueva() -> None:
    denuncia = denuncia_completa(
        _catalogo(),
        tipo="robo_total",
        fecha_siniestro="2026-04-03",
        fecha_denuncia="2026-04-04",
    )
    assert "robo_total_poliza_nueva" in _codigos(denuncia, vigencia_desde="2026-04-01")
    assert DIAS_POLIZA_NUEVA == 15


def test_las_senales_no_cambian_el_estado_ni_el_crm() -> None:
    pedido = PedidoGuiado(
        poliza_o_patente=POLIZA_SENALES,
        tipo_siniestro="robo_total",
        fecha_siniestro="2026-04-03",
        relato="Le robaron el auto completo dos días después de contratar.",
        tercero="ninguno",
        documentos_declarados="registro_conductor, cedula_vehiculo, denuncia_policial",
        formato_legajo="crm",
    )
    resultado = guiar_denuncia(DATOS, pedido)
    assert resultado.estado == "lista_para_revision"
    assert resultado.siguiente_paso == SIGUIENTE_PASO
    assert resultado.legajo is not None
    nombres = [
        campo.nombre_interno for campo in cargar_campos_crm(DATOS / "campos_crm.yaml").campos
    ]
    assert list(resultado.legajo.keys()) == nombres
    codigos = {item.codigo for item in resultado.senales_para_revision}
    assert {"siniestro_cerca_del_inicio", "robo_total_poliza_nueva"} <= codigos
    texto = json.dumps(resultado.model_dump(), ensure_ascii=False).lower()
    for palabra in _PROHIBIDO_SENAL:
        assert palabra not in texto
    incompleta = guiar_denuncia(
        DATOS,
        pedido.model_copy(update={"relato": "desconocido"}),
    )
    assert incompleta.estado == "incompleta"
    assert incompleta.legajo is None
    assert incompleta.siguiente_paso == SIGUIENTE_PASO


def _catalogo() -> Catalogo:
    return cargar_catalogo(DATOS / "documentos_por_tipo.yaml")
