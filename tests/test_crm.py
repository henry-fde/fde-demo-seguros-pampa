"""CRM simulado y registro defensivo. No gasta créditos ni abre la red."""

import json
import shutil
from pathlib import Path
from typing import Any, cast

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from pampa.api import crear_app
from pampa.cli import ejecutar
from pampa.config import Ajustes
from pampa.crm import MemoriaCrm, crear_crm
from pampa.crm_cliente import (
    ErrorDeRed,
    Politica,
    RespuestaHttp,
    entregar,
    registrar_defensivo,
    registrar_ingenuo,
    registrar_legajo,
)
from pampa.guiar import preparar_registro
from pampa.modelos import PedidoGuiado
from tests.fabrica import DATOS, PROHIBIDO, RAIZ

_EJEMPLO = RAIZ / "docs" / "agente" / "ejemplo-denuncia.json"
_SENALES = RAIZ / "docs" / "agente" / "ejemplo-senales.json"
_FOTO = "FOTO-7K2QP"
_POLITICA = Politica(espera_s=0.0, tope_espera_s=5.0)
HEADER = "x-faro-tool-secret"
SECRETO = "secreto-de-prueba"


def _yaml(
    tope: int = 30,
    fallos: int = 0,
    espera: int = 0,
    reintento: int = 1,
    exigir: list[str] | None = None,
) -> str:
    lineas = [
        f"tope_pedidos: {tope}",
        f"fallos_antes_de_aceptar: {fallos}",
        f"espera_demo_ms: {espera}",
        f"reintento_despues_s: {reintento}",
    ]
    extra = exigir or []
    if extra:
        lineas.append("exigir_ademas:")
        lineas.extend(f"  - {nombre}" for nombre in extra)
    else:
        lineas.append("exigir_ademas: []")
    return "\n".join(lineas) + "\n"


def _directorio(tmp_path: Path, **cambios: int | list[str]) -> Path:
    destino = tmp_path / "data"
    shutil.copytree(DATOS, destino)
    (destino / "crm_simulado.yaml").write_text(_yaml(**cambios), encoding="utf-8")  # type: ignore[arg-type]
    return destino


def _pedido(**cambios: object) -> PedidoGuiado:
    bruto = json.loads(_EJEMPLO.read_text(encoding="utf-8"))
    if not isinstance(bruto, dict):
        raise AssertionError
    bruto.update(cambios)
    return PedidoGuiado.model_validate(bruto)


def _cuerpo(**cambios: object) -> dict[str, Any]:
    _resultado, cuerpo = preparar_registro(DATOS, _pedido(**cambios))
    if cuerpo is None:
        raise AssertionError
    return cuerpo


def _memoria(aplicacion: FastAPI) -> MemoriaCrm:
    return cast(MemoriaCrm, aplicacion.state.memoria)


def _como_respuesta(respuesta: Any) -> RespuestaHttp:
    carga = respuesta.json()
    if not isinstance(carga, dict):
        carga = {}
    headers = {str(clave).lower(): str(valor) for clave, valor in respuesta.headers.items()}
    return RespuestaHttp(respuesta.status_code, headers, carga)


def test_un_201_deja_un_solo_legajo(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path))
    cuerpo = _cuerpo()
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            lambda _segundos: None,
        )
        assert registro.estado == "registrado"
        assert registro.intentos == 1
        assert registro.id_crm is not None
        assert _memoria(aplicacion).cantidad() == 1
        consulta = cliente.get(f"/api/v1/legajos/{cuerpo['CLM_ID']}")
    assert consulta.status_code == 200
    assert consulta.json()["id_crm"] == registro.id_crm


def test_el_timeout_despues_de_guardar_no_duplica(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path))
    cuerpo = _cuerpo()
    vistos: list[int] = []
    with TestClient(aplicacion) as cliente:

        def enviar(carga: dict[str, Any]) -> RespuestaHttp:
            respuesta = _como_respuesta(cliente.post("/api/v1/legajos", json=carga))
            vistos.append(respuesta.status)
            if len(vistos) == 1:
                raise ErrorDeRed("timeout")
            return respuesta

        registro = registrar_defensivo(enviar, cuerpo, set(cuerpo), _POLITICA, lambda _s: None)
    assert vistos == [201, 200]
    assert registro.estado == "registrado"
    assert registro.intentos == 2
    assert _memoria(aplicacion).cantidad() == 1
    guardado = _memoria(aplicacion).legajos[str(cuerpo["CLM_ID"])]
    assert guardado.id_crm == registro.id_crm


def test_un_409_con_el_mismo_legajo_cuenta_como_registrado() -> None:
    cuerpo = _cuerpo()
    esperas: list[float] = []

    def enviar(carga: dict[str, Any]) -> RespuestaHttp:
        return RespuestaHttp(
            409,
            {},
            {"estado": "ya_existe", "id_crm": "CRM-ZZZZZ", "legajo": carga},
        )

    registro = registrar_defensivo(enviar, cuerpo, set(cuerpo), _POLITICA, esperas.append)
    assert registro.estado == "registrado"
    assert registro.id_crm == "CRM-ZZZZZ"
    assert registro.intentos == 1
    assert esperas == []


def test_un_409_de_otro_legajo_no_cuenta() -> None:
    cuerpo = _cuerpo()
    esperas: list[float] = []

    def enviar(_carga: dict[str, Any]) -> RespuestaHttp:
        return RespuestaHttp(
            409,
            {},
            {
                "estado": "ya_existe",
                "id_crm": "CRM-ZZZZZ",
                "legajo": {"CLM_ID": "DEN-OTRO1"},
            },
        )

    registro = registrar_defensivo(enviar, cuerpo, set(cuerpo), _POLITICA, esperas.append)
    assert registro.estado == "no_registrado"
    assert registro.codigo == "respuesta_ajena"
    assert registro.intentos == 1
    assert esperas == []


def test_un_503_y_despues_un_201_dejan_un_legajo(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path, fallos=1))
    cuerpo = _cuerpo()
    esperas: list[float] = []
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            esperas.append,
        )
    assert registro.estado == "registrado"
    assert registro.intentos == 2
    assert esperas == [0.0]
    assert _memoria(aplicacion).cantidad() == 1


def test_el_503_se_corta_en_el_tercer_intento(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path, fallos=9))
    cuerpo = _cuerpo()
    esperas: list[float] = []
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            esperas.append,
        )
    assert registro.estado == "no_registrado"
    assert registro.codigo == "transitorio"
    assert registro.reintentable is True
    assert registro.intentos == 3
    assert len(esperas) == 2
    assert _memoria(aplicacion).cantidad() == 0


def test_un_429_espera_el_retry_after_y_no_la_espera_propia(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path, tope=0, reintento=2))
    esperas: list[float] = []
    politica = Politica(espera_s=0.4, tope_espera_s=5.0)
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            {"CLM_ID": "DEN-TEST1"},
            set(),
            politica,
            esperas.append,
        )
    assert registro.estado == "no_registrado"
    assert registro.codigo == "tope"
    assert registro.intentos == 3
    assert esperas == [2.0, 2.0]
    assert _memoria(aplicacion).cantidad() == 0


def test_el_retry_after_largo_se_recorta(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path, tope=0, reintento=30))
    esperas: list[float] = []
    with TestClient(aplicacion) as cliente:
        registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            {"CLM_ID": "DEN-TEST1"},
            set(),
            Politica(espera_s=0.2, tope_espera_s=5.0),
            esperas.append,
        )
    assert esperas == [5.0, 5.0]


def test_sin_retry_after_usa_la_espera_propia() -> None:
    esperas: list[float] = []

    def enviar(_carga: dict[str, Any]) -> RespuestaHttp:
        return RespuestaHttp(429, {}, {"detail": "Demasiadas solicitudes.", "status_code": 429})

    registro = registrar_defensivo(
        enviar,
        {"CLM_ID": "DEN-TEST1"},
        set(),
        Politica(espera_s=0.4, tope_espera_s=5.0),
        esperas.append,
    )
    assert registro.codigo == "tope"
    assert esperas == [0.4, 0.4]


def test_el_campo_nuevo_no_se_inventa_ni_se_reintenta(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path, exigir=["CANAL_AVISO"]))
    cuerpo = _cuerpo()
    enviados: list[dict[str, Any]] = []
    esperas: list[float] = []
    with TestClient(aplicacion) as cliente:

        def enviar(carga: dict[str, Any]) -> RespuestaHttp:
            enviados.append(carga)
            return _como_respuesta(cliente.post("/api/v1/legajos", json=carga))

        registro = registrar_defensivo(enviar, cuerpo, set(cuerpo), _POLITICA, esperas.append)
        assert registro.estado == "no_registrado"
        assert registro.codigo == "campos_obligatorios"
        assert registro.campos_faltantes == ["CANAL_AVISO"]
        assert registro.fuera_de_contrato == ["CANAL_AVISO"]
        assert registro.reintentable is False
        assert registro.intentos == 1
        assert esperas == []
        assert "CANAL_AVISO" not in enviados[0]
        assert _memoria(aplicacion).cantidad() == 0
        ingenuo = registrar_ingenuo(enviar, cuerpo, set(cuerpo), _POLITICA, esperas.append)
    assert ingenuo.estado == "registrado"
    assert ingenuo.id_crm is None
    assert ingenuo.intentos == 1
    assert _memoria(aplicacion).cantidad() == 0


def test_el_camino_por_defecto_informa_el_rechazo(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path, exigir=["CANAL_AVISO"]))
    cuerpo = _cuerpo()
    with TestClient(aplicacion) as cliente:
        registro = registrar_legajo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            lambda _s: None,
        )
    assert registro.estado == "no_registrado"
    assert registro.intentos == 1
    assert _memoria(aplicacion).cantidad() == 0


def test_el_imprevisto_se_activa_al_releer_el_yaml(tmp_path: Path) -> None:
    directorio = _directorio(tmp_path)
    aplicacion = crear_crm(directorio)
    with TestClient(aplicacion) as cliente:
        primero = cliente.post("/api/v1/legajos", json=_cuerpo())
        assert primero.status_code == 201
        (directorio / "crm_simulado.yaml").write_text(
            _yaml(exigir=["CANAL_AVISO"]),
            encoding="utf-8",
        )
        segundo = cliente.post("/api/v1/legajos", json=_cuerpo())
    assert segundo.status_code == 422
    assert segundo.json()["campos"] == ["CANAL_AVISO"]
    assert _memoria(aplicacion).cantidad() == 1


def test_la_foto_pasa_a_cargado_con_su_referencia(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path))
    documentos = f"registro_conductor, cedula_vehiculo, fotos_danos:{_FOTO}"
    cuerpo = _cuerpo(documentos_declarados=documentos)
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            lambda _s: None,
        )
        consulta = cliente.get(f"/api/v1/legajos/{cuerpo['CLM_ID']}")
    assert registro.estado == "registrado"
    guardados = consulta.json()["legajo"]["DOC_ADJ"]
    fotos = next(item for item in guardados if item["tipo"] == "fotos_danos")
    assert fotos == {"tipo": "fotos_danos", "carga": "cargado", "referencia": _FOTO}
    otros = [item for item in guardados if item["tipo"] != "fotos_danos"]
    assert otros
    assert all(item["carga"] == "pendiente_de_carga" for item in otros)
    assert all("referencia" not in item for item in otros)


def test_la_referencia_invalida_no_se_guarda(tmp_path: Path) -> None:
    aplicacion = crear_crm(_directorio(tmp_path))
    cuerpo = _cuerpo(documentos_declarados="registro_conductor, cedula_vehiculo, fotos_danos:NO")
    esperas: list[float] = []
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            esperas.append,
        )
    assert registro.estado == "no_registrado"
    assert registro.codigo == "referencia_invalida"
    assert registro.intentos == 1
    assert esperas == []
    assert _memoria(aplicacion).cantidad() == 0


def test_el_legajo_incompleto_no_llama_al_crm() -> None:
    llamadas = {"n": 0}

    def enviar(carga: dict[str, Any]) -> RespuestaHttp:
        llamadas["n"] += 1
        raise AssertionError(carga)

    resultado = entregar(
        DATOS,
        _pedido(documentos_declarados="ninguno", relato="desconocido"),
        crm_url="http://127.0.0.1:8001",
        enviar=enviar,
        dormir=lambda _segundos: None,
    )
    assert llamadas["n"] == 0
    assert resultado.estado == "incompleta"
    assert resultado.registro.estado == "no_intentado"


def test_las_senales_siguen_fuera_del_legajo(tmp_path: Path) -> None:
    pedido = PedidoGuiado.model_validate_json(_SENALES.read_text(encoding="utf-8"))
    resultado, cuerpo = preparar_registro(DATOS, pedido)
    assert cuerpo is not None
    assert "senales_para_revision" not in cuerpo
    aplicacion = crear_crm(_directorio(tmp_path))
    with TestClient(aplicacion) as cliente:
        registro = registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            lambda _s: None,
        )
    assert registro.estado == "registrado"
    assert resultado.senales_para_revision
    assert "liquidador" in resultado.siguiente_paso


def test_el_log_no_trae_relato_ni_patente(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    marca = "MarcaUnicaDeLog"
    aplicacion = crear_crm(_directorio(tmp_path))
    cuerpo = _cuerpo(relato=marca)
    with TestClient(aplicacion) as cliente:
        registrar_defensivo(
            lambda carga: _como_respuesta(cliente.post("/api/v1/legajos", json=carga)),
            cuerpo,
            set(cuerpo),
            _POLITICA,
            lambda _s: None,
        )
    err = capsys.readouterr().err
    assert marca not in err
    assert "QQ025ZZ" not in err
    assert "registro_crm" in err


def test_la_tool_agrega_registro_sin_tocar_el_legajo() -> None:
    aplicacion_crm = crear_crm(DATOS)
    with TestClient(aplicacion_crm) as crm:

        def enviar(carga: dict[str, Any]) -> RespuestaHttp:
            return _como_respuesta(crm.post("/api/v1/legajos", json=carga))

        api = crear_app(
            Ajustes(
                nivel_log="ERROR",
                dir_datos=str(DATOS),
                tool_secret_header=HEADER,
                tool_secret=SECRETO,
                crm_url="http://127.0.0.1:8001",
            )
        )
        api.state.enviar_crm = enviar
        pedido = json.loads(_EJEMPLO.read_text(encoding="utf-8"))
        with TestClient(api) as cliente:
            respuesta = cliente.post(
                "/api/v1/denuncias/guiada",
                json=pedido,
                headers={HEADER: SECRETO},
            )
    assert respuesta.status_code == 200
    cuerpo = respuesta.json()
    assert cuerpo["estado"] == "lista_para_revision"
    assert cuerpo["registro"]["estado"] == "registrado"
    assert cuerpo["registro"]["intentos"] == 1
    assert "registro" not in cuerpo["legajo"]
    assert "liquidador" in cuerpo["siguiente_paso"]
    for palabra in PROHIBIDO:
        assert palabra not in respuesta.text.lower()
    assert _memoria(aplicacion_crm).cantidad() == 1


def test_sin_crm_url_el_registro_no_se_intenta() -> None:
    llamadas = {"n": 0}

    def enviar(carga: dict[str, Any]) -> RespuestaHttp:
        llamadas["n"] += 1
        raise AssertionError(carga)

    api = crear_app(
        Ajustes(
            nivel_log="ERROR",
            dir_datos=str(DATOS),
            tool_secret_header=HEADER,
            tool_secret=SECRETO,
            crm_url="",
        )
    )
    api.state.enviar_crm = enviar
    pedido = json.loads(_EJEMPLO.read_text(encoding="utf-8"))
    with TestClient(api) as cliente:
        respuesta = cliente.post(
            "/api/v1/denuncias/guiada",
            json=pedido,
            headers={HEADER: SECRETO},
        )
    assert respuesta.status_code == 200
    assert respuesta.json()["registro"]["estado"] == "no_intentado"
    assert llamadas["n"] == 0


def test_registrar_por_la_cli(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    aplicacion = crear_crm(DATOS)

    def falso(url_base: str, cuerpo: dict[str, Any], timeout: float = 2.0) -> RespuestaHttp:
        del url_base, timeout
        with TestClient(aplicacion) as cliente:
            return _como_respuesta(cliente.post("/api/v1/legajos", json=cuerpo))

    monkeypatch.setattr("pampa.crm_cliente.enviar_json", falso)
    monkeypatch.setenv("CRM_BASE_URL", "http://127.0.0.1:8001")
    assert ejecutar(["registrar", str(_EJEMPLO)]) == 0
    salida = capsys.readouterr().out
    assert "Registro: registrado" in salida
    assert "Intentos: 1" in salida
    assert "Id en el CRM: CRM-" in salida
    assert "fotos_danos (pendiente de carga)" in salida
    assert "El estado no es un veredicto de cobertura." in salida
    for palabra in PROHIBIDO:
        assert palabra not in salida.lower()


def test_sin_url_la_cli_no_registra(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("CRM_BASE_URL", "")
    codigo = ejecutar(["registrar", str(_EJEMPLO)])
    assert codigo == 2
    assert "CRM_BASE_URL" in capsys.readouterr().out


def test_la_url_no_acepta_credenciales(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CRM_BASE_URL", "http://user:pass@127.0.0.1:8001")
    with pytest.raises(ValueError):
        Ajustes(nivel_log="ERROR", dir_datos=str(DATOS))
