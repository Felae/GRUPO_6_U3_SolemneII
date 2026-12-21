"""
Pruebas automáticas del proyecto (sin conexión a Internet).

Se reemplaza la llamada a la API por registros de PRUEBA con la misma
estructura JSON que entrega datos.gob.cl, para verificar que la limpieza,
el análisis y la aplicación funcionan sin errores.

Ejecutar:  python -m pytest tests -q
"""

import os
import random
import sys
from unittest import mock


RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import api_client as api  # noqa: E402
import procesamiento as pr  # noqa: E402


def registros_de_prueba(n: int = 400, semilla: int = 7) -> list[dict]:
    """Genera registros ficticios con los mismos campos que la API real."""
    rnd = random.Random(semilla)
    regiones = list(pr.REGIONES)
    regs = []
    for i in range(n):
        cod = rnd.choice(regiones)
        regs.append({
            "_id": i + 1,
            "EstablecimientoCodigo": str(100000 + i),
            "EstablecimientoGlosa": f"Establecimiento de prueba {i}",
            "RegionCodigo": cod,
            "RegionGlosa": "Glosa original",
            "ComunaGlosa": rnd.choice(["Comuna A", "Comuna B", "Comuna C", None]),
            "SeremiSaludGlosa_ServicioDeSaludGlosa": "Servicio X",
            "TipoEstablecimientoGlosa": rnd.choice(["Hospital", "Posta de Salud Rural (PSR)",
                                                    "Centro de Salud Familiar (CESFAM)", "Clínica"]),
            "TipoSistemaSaludGlosa": rnd.choice(["Público", "Privado", "Gendamería", None]),
            "DependenciaAdministrativa": "Servicio de Salud",
            "NivelAtencionEstabglosa": rnd.choice(["Primario", "Secundario", "No Aplica"]),
            "NivelComplejidadEstabGlosa": rnd.choice(["Alta Complejidad", "Baja Complejidad", None]),
            "TipoAtencionEstabGlosa": "Atención Abierta-Ambulatoria",
            "TieneServicioUrgencia": rnd.choice(["SI", "NO"]),
            "TipoUrgencia": rnd.choice(["Urgencia Ambulatoria SUR", "No Aplica"]),
            "EstadoFuncionamiento": rnd.choice(["Vigente en Operación Habitual",
                                                "Vigente en operación habitual", "Cerrado", None]),
            "FechaInicioFuncionamientoEstab": rnd.choice([None, f"01-03-{rnd.randint(1980, 2024)}"]),
            "TipoViaGlosa": "Calle", "NombreVia": "Calle Falsa", "Numero": "123",
            "TelefonoMovil_TelefonoFijo": None,
            "Latitud": rnd.choice([str(rnd.uniform(-45, -18)), None, "0"]),
            "Longitud": str(rnd.uniform(-73, -69)),
        })
    return regs


def test_limpieza_unifica_categorias():
    df = pr.limpiar_datos(pr.construir_dataframe(registros_de_prueba()))
    assert set(df["estado"]) <= {"Vigente", "Cerrado", pr.SIN_INFO}
    assert "Gendamería" not in set(df["sistema"])
    assert "Urgencia Ambulatoria SUR" not in set(df["tipo_urgencia"])
    assert df["lat"].dropna().between(pr.LAT_MIN, pr.LAT_MAX).all()   # el "0" se descarta
    assert str(df["region"].dtype) == "category"


def test_indicadores_y_conteos_cuadran():
    df = pr.limpiar_datos(pr.construir_dataframe(registros_de_prueba()))
    k = pr.indicadores(df)
    assert k["total"] == len(df)
    assert pr.conteo_por(df, "region").sum() == len(df)
    assert pr.conteo_por(df, "tipo", top=2).sum() == len(df)       # 'Otros' conserva el total
    assert pr.tabla_cruzada(df, "region", "sistema", True).sum(axis=1).round().eq(100).all()


def test_paginacion_api():
    """La función de la API debe recorrer todas las páginas hasta el total."""
    datos = registros_de_prueba(2500)

    def falso_get(url, parametros):
        o, lim = parametros["offset"], parametros["limit"]
        return {"total": len(datos), "fields": [], "records": datos[o:o + lim]}

    with mock.patch.object(api, "_get", side_effect=falso_get) as llamado:
        registros, _ = api.obtener_registros()
    assert len(registros) == 2500
    assert llamado.call_count == 3


def test_app_se_ejecuta_sin_errores():
    from streamlit.testing.v1 import AppTest

    with mock.patch.object(api, "obtener_registros", return_value=(registros_de_prueba(), [])), \
         mock.patch.object(api, "obtener_metadatos", return_value={"titulo": "Prueba"}):
        at = AppTest.from_file(os.path.join(RAIZ, "app.py"), default_timeout=60).run()
        assert not at.exception, at.exception
        assert len(at.tabs) == 7

        # Interacción: filtrar una región y buscar por nombre
        at.sidebar.multiselect[1].set_value(["Metropolitana"]).run()
        assert not at.exception
        at.sidebar.text_input[0].input("prueba 1").run()
        assert not at.exception

        # Filtro sin resultados -> mensaje de advertencia, sin errores
        at.sidebar.text_input[0].input("zzzz-no-existe").run()
        assert not at.exception
        assert at.warning
