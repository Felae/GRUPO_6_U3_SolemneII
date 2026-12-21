"""Pruebas complementarias de fallos de API y estructura de datos."""
from unittest import mock
import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import api_client as api
import procesamiento as pr


def test_api_rechaza_pagina_vacia_incompleta():
    with mock.patch.object(api, "_get", side_effect=[
        {"total": 2, "fields": [], "records": [{"a": 1}]},
        {"total": 2, "fields": [], "records": []},
    ]):
        with pytest.raises(api.ErrorAPI, match="página vacía"):
            api.obtener_registros()


def test_api_paginacion_completa():
    with mock.patch.object(api, "_get", side_effect=[
        {"total": 3, "fields": [], "records": [{"a": 1}, {"a": 2}]},
        {"total": 3, "fields": [], "records": [{"a": 3}]},
    ]):
        registros, _ = api.obtener_registros()
    assert len(registros) == 3


def test_cambio_esquema_no_falla_incomprensiblemente():
    import pandas as pd
    with pytest.raises(ValueError, match="Faltan columnas esenciales"):
        pr.limpiar_datos(pd.DataFrame({"otra": [1]}))


def test_columnas_opcionales_ausentes_no_detienen_analisis():
    from test_proyecto import registros_de_prueba
    muestras = registros_de_prueba(5)
    for registro in muestras:
        for campo in ("DependenciaAdministrativa", "TipoAtencionEstabGlosa",
                      "TipoViaGlosa", "SeremiSaludGlosa_ServicioDeSaludGlosa"):
            registro.pop(campo, None)
    resultado = pr.limpiar_datos(pr.construir_dataframe(muestras))
    assert len(resultado) == 5
    assert resultado["dependencia"].eq(pr.SIN_INFO).all()
    assert resultado["tipo_atencion"].eq(pr.SIN_INFO).all()

def test_normalizacion_urgencias():
    from test_proyecto import registros_de_prueba

    registros = registros_de_prueba(5)
    valores = ["SI", "NO", "No", "No Aplica", None]

    for registro, valor in zip(registros, valores):
        registro["TieneServicioUrgencia"] = valor

    df = pr.limpiar_datos(pr.construir_dataframe(registros))

    assert df["urgencia"].tolist() == [
        "Sí", "No", "No", "No Aplica", "Sin información"
    ]