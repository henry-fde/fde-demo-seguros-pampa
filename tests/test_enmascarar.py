"""Patentes argentinas y datos de la muestra no salen en claro."""

from pampa.enmascarar import (
    enmascarar_legajo_tool,
    enmascarar_texto,
    ocultar_patente_campo,
)


def test_oculta_mercosur_y_formato_viejo() -> None:
    assert ocultar_patente_campo("QQ002ZZ") == "****2ZZ"
    assert ocultar_patente_campo("AA123BB") == "****3BB"
    assert ocultar_patente_campo("ABC123") == "***123"
    assert ocultar_patente_campo("abc 123") == "***123"


def test_enmascara_los_dos_formatos_en_el_relato() -> None:
    texto = "Chocó el QQ002ZZ con el ABC123 de Conductor ficticio 08."
    limpio = enmascarar_texto(texto)
    assert "QQ002ZZ" not in limpio
    assert "ABC123" not in limpio
    assert "Conductor ficticio 08" not in limpio
    assert "[patente]" in limpio
    assert "[nombre]" in limpio


def test_el_legajo_de_la_tool_deja_tres_caracteres() -> None:
    salida = enmascarar_legajo_tool(
        {
            "PAT_VEH": "QQ002ZZ",
            "patente_del_vehiculo": "AA123BB",
            "TER_PAT": "ABC123",
            "RELATO": "Granizo sobre QQ 002 ZZ.",
            "CLM_ID": "DEN-TEST1",
        }
    )
    assert salida["PAT_VEH"] == "****2ZZ"
    assert salida["patente_del_vehiculo"] == "****3BB"
    assert salida["TER_PAT"] == "***123"
    assert "QQ" not in str(salida["RELATO"])
    assert salida["CLM_ID"] == "DEN-TEST1"
