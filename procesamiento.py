"""
procesamiento.py
----------------
Limpieza, transformación y análisis de los datos de Establecimientos de Salud
obtenidos desde la API de datos.gob.cl.

Se separa del archivo de la aplicación (app.py) para que la lógica de
análisis pueda reutilizarse y probarse de forma independiente.
"""

import pandas as pd

# --- Nombres de columnas -----------------------------------------------------
# La API entrega nombres largos; se renombran a nombres cortos y legibles.
RENOMBRAR = {
    "EstablecimientoCodigo": "codigo",
    "EstablecimientoGlosa": "nombre",
    "RegionCodigo": "region_cod",
    "RegionGlosa": "region",
    "ComunaGlosa": "comuna",
    "SeremiSaludGlosa_ServicioDeSaludGlosa": "servicio_salud",
    "TipoEstablecimientoGlosa": "tipo",
    "TipoSistemaSaludGlosa": "sistema",
    "DependenciaAdministrativa": "dependencia",
    "NivelAtencionEstabglosa": "nivel_atencion",
    "NivelComplejidadEstabGlosa": "complejidad",
    "TipoAtencionEstabGlosa": "tipo_atencion",
    "TieneServicioUrgencia": "urgencia",
    "TipoUrgencia": "tipo_urgencia",
    "EstadoFuncionamiento": "estado",
    "FechaInicioFuncionamientoEstab": "fecha_inicio",
    "TipoViaGlosa": "tipo_via",
    "NombreVia": "via",
    "Numero": "numero",
    "TelefonoMovil_TelefonoFijo": "telefono",
    "Latitud": "lat",
    "Longitud": "lon",
}

# Orden geográfico de norte a sur (código de región -> nombre corto)
REGIONES = {
    "15": "Arica y Parinacota", "01": "Tarapacá", "02": "Antofagasta",
    "03": "Atacama", "04": "Coquimbo", "05": "Valparaíso",
    "13": "Metropolitana", "06": "O'Higgins", "07": "Maule", "16": "Ñuble",
    "08": "Biobío", "09": "La Araucanía", "14": "Los Ríos", "10": "Los Lagos",
    "11": "Aysén", "12": "Magallanes",
}
ORDEN_REGIONES = list(REGIONES.values())

# Correcciones de inconsistencias detectadas al explorar los datos
CORRECCIONES_SISTEMA = {"Gendamería": "Gendarmería"}
CORRECCIONES_URGENCIA = {"Urgencia Ambulatoria SUR": "Urgencia Ambulatoria (SUR)"}

SIN_INFO = "Sin información"

# Límites aproximados del territorio chileno (incluye Isla de Pascua)
LAT_MIN, LAT_MAX = -56.5, -17.0
LON_MIN, LON_MAX = -110.0, -66.0


def construir_dataframe(registros: list[dict]) -> pd.DataFrame:
    """Convierte la lista de registros JSON de la API en un DataFrame crudo."""
    return pd.DataFrame.from_records(registros)


def _normalizar_estado(valor) -> str:
    """Unifica 'Vigente en Operación Habitual' / 'Vigente en operación habitual'."""
    if pd.isna(valor):
        return SIN_INFO
    texto = str(valor).strip().lower()
    if texto.startswith("vigente"):
        return "Vigente"
    if texto.startswith("cerrado"):
        return "Cerrado"
    return str(valor).strip()


def limpiar_datos(df_crudo: pd.DataFrame) -> pd.DataFrame:
    """
    Aplica las reglas de limpieza:
      1. Selecciona y renombra las columnas de interés.
      2. Elimina espacios sobrantes en los textos.
      3. Unifica categorías escritas de forma distinta.
      4. Reemplaza valores nulos de categorías por 'Sin información'.
      5. Convierte coordenadas a número y descarta las que caen fuera de Chile.
      6. Convierte la fecha de inicio (dd-mm-aaaa) a tipo fecha y extrae el año.
    """
    requeridas = {"EstablecimientoCodigo", "EstablecimientoGlosa",
                  "RegionCodigo", "RegionGlosa", "ComunaGlosa",
                  "TipoEstablecimientoGlosa", "TipoSistemaSaludGlosa",
                  "NivelAtencionEstabglosa", "NivelComplejidadEstabGlosa",
                  "TieneServicioUrgencia", "TipoUrgencia", "EstadoFuncionamiento",
                  "Latitud", "Longitud", "FechaInicioFuncionamientoEstab",
                  "NombreVia", "Numero", "TelefonoMovil_TelefonoFijo"}
    faltantes = sorted(requeridas - set(df_crudo.columns))
    if faltantes:
        raise ValueError("La API cambió su estructura. Faltan columnas esenciales: "
                         + ", ".join(faltantes))
    # Los campos no esenciales pueden no aparecer en una version del recurso.
    # Se crean como valores ausentes sin inventar informacion de establecimientos.
    df_fuente = df_crudo.copy()
    for columna in RENOMBRAR:
        if columna not in df_fuente.columns:
            df_fuente[columna] = pd.NA
    df = df_fuente[list(RENOMBRAR)].rename(columns=RENOMBRAR).copy()

    # 2. Textos sin espacios al inicio/fin
    for col in df.columns:
        df[col] = df[col].apply(lambda v: v.strip() if isinstance(v, str) else v)

    # 3. Unificación de categorías
    df["estado"] = df["estado"].apply(_normalizar_estado)
    df["sistema"] = df["sistema"].replace(CORRECCIONES_SISTEMA)
    df["tipo_urgencia"] = df["tipo_urgencia"].replace(CORRECCIONES_URGENCIA)
    df["urgencia"] = df["urgencia"].replace({"SI": "Sí", "NO": "No"})

    # Región: nombre corto y ordenado de norte a sur
    df["region_cod"] = df["region_cod"].astype(str).str.zfill(2)
    df["region"] = df["region_cod"].map(REGIONES).fillna(df["region"])
    df["region"] = pd.Categorical(df["region"], categories=ORDEN_REGIONES, ordered=True)

    # 4. Nulos en categorías
    for col in ["sistema", "tipo", "complejidad", "nivel_atencion", "urgencia",
                "tipo_urgencia", "dependencia", "tipo_atencion", "comuna"]:
        df[col] = df[col].fillna(SIN_INFO)

    # 5. Coordenadas
    df["lat"] = pd.to_numeric(df["lat"], errors="coerce")
    df["lon"] = pd.to_numeric(df["lon"], errors="coerce")
    fuera = ~df["lat"].between(LAT_MIN, LAT_MAX) | ~df["lon"].between(LON_MIN, LON_MAX)
    df.loc[fuera, ["lat", "lon"]] = pd.NA
    df["lat"] = df["lat"].astype(float)
    df["lon"] = df["lon"].astype(float)

    # 6. Fecha de inicio de funcionamiento
    df["fecha_inicio"] = pd.to_datetime(df["fecha_inicio"], format="%d-%m-%Y", errors="coerce")
    df["anio_inicio"] = df["fecha_inicio"].dt.year.astype("Int64")

    # Dirección legible para la tabla
    df["direccion"] = (df["via"].fillna("").astype(str) + " "
                       + df["numero"].fillna("").astype(str)).str.strip()

    return df


# ----------------------------------------------------------------------------
# Funciones de análisis
# ----------------------------------------------------------------------------

def indicadores(df: pd.DataFrame) -> dict:
    """Calcula los indicadores clave (KPIs) del subconjunto filtrado."""
    total = len(df)
    if total == 0:
        return {"total": 0, "publicos": 0, "privados": 0, "pct_publico": 0.0,
                "con_urgencia": 0, "pct_urgencia": 0.0, "alta": 0, "comunas": 0}
    publicos = int((df["sistema"] == "Público").sum())
    privados = int((df["sistema"] == "Privado").sum())
    urg = int((df["urgencia"] == "Sí").sum())
    return {
        "total": total,
        "publicos": publicos,
        "privados": privados,
        "pct_publico": 100 * publicos / total,
        "con_urgencia": urg,
        "pct_urgencia": 100 * urg / total,
        "alta": int((df["complejidad"] == "Alta Complejidad").sum()),
        "comunas": int(df.loc[df["comuna"] != SIN_INFO, "comuna"].nunique()),
    }


def conteo_por(df: pd.DataFrame, columna: str, top: int | None = None,
               agrupar_resto: bool = True) -> pd.Series:
    """
    Cuenta establecimientos por categoría, de mayor a menor.
    Si `top` se indica, agrupa el resto en la categoría 'Otros'.
    """
    conteo = df[columna].value_counts(sort=True)
    if columna == "region":
        conteo = df[columna].value_counts(sort=False).reindex(ORDEN_REGIONES).fillna(0).astype(int)
        return conteo[conteo > 0]
    if top is not None and len(conteo) > top:
        principales = conteo.iloc[:top]
        if agrupar_resto:
            principales = pd.concat([principales, pd.Series({"Otros": conteo.iloc[top:].sum()})])
        conteo = principales
    return conteo


def tabla_cruzada(df: pd.DataFrame, filas: str, columnas: str,
                  porcentaje: bool = False) -> pd.DataFrame:
    """Tabla de contingencia (filas x columnas); opcionalmente en % por fila."""
    tabla = pd.crosstab(df[filas], df[columnas])
    if porcentaje:
        tabla = (tabla.div(tabla.sum(axis=1), axis=0) * 100).round(1)
    return tabla


def ranking_comunas(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """Comunas con más establecimientos, con su región y % del total filtrado."""
    base = df[df["comuna"] != SIN_INFO]
    tabla = (base.groupby(["comuna", "region"], observed=True)
             .size().reset_index(name="establecimientos")
             .sort_values("establecimientos", ascending=False).head(n))
    tabla["% del total"] = (100 * tabla["establecimientos"] / max(len(df), 1)).round(1)
    return tabla.reset_index(drop=True)


def aperturas_por_anio(df: pd.DataFrame, desde: int = 1990) -> pd.Series:
    """Número de establecimientos según el año en que iniciaron funcionamiento."""
    anios = df["anio_inicio"].dropna()
    anios = anios[anios >= desde]
    if anios.empty:
        return pd.Series(dtype=int)
    serie = anios.value_counts().sort_index()
    rango = range(int(serie.index.min()), int(serie.index.max()) + 1)
    return serie.reindex(rango, fill_value=0)


def reporte_calidad(df_crudo: pd.DataFrame) -> pd.DataFrame:
    """
    Porcentaje de valores vacíos por columna en los datos ORIGINALES
    (antes de limpiar), para documentar la calidad del conjunto de datos.
    """
    columnas = [c for c in RENOMBRAR if c in df_crudo.columns]
    datos = df_crudo[columnas]
    textos_vacios = datos.apply(lambda s: s.astype(str).str.strip().eq("") & s.notna())
    vacios = datos.isna() | textos_vacios
    tabla = pd.DataFrame({
        "columna": [RENOMBRAR[c] for c in columnas],
        "vacíos": vacios.sum().values,
        "% vacíos": (100 * vacios.mean()).round(1).values,
    })
    return tabla.sort_values("% vacíos", ascending=False).reset_index(drop=True)


def inconsistencias(df_crudo: pd.DataFrame) -> list[str]:
    """Lista textual de las inconsistencias encontradas y corregidas."""
    hallazgos = []
    if "EstadoFuncionamiento" in df_crudo:
        variantes = sorted(v for v in df_crudo["EstadoFuncionamiento"].dropna().unique()
                           if str(v).lower().startswith("vigente"))
        if len(variantes) > 1:
            hallazgos.append("Estado 'Vigente' escrito de " + str(len(variantes))
                             + " formas distintas: " + " / ".join(variantes))
    if "TipoSistemaSaludGlosa" in df_crudo and (df_crudo["TipoSistemaSaludGlosa"] == "Gendamería").any():
        n = int((df_crudo["TipoSistemaSaludGlosa"] == "Gendamería").sum())
        hallazgos.append(f"Error de ortografía 'Gendamería' en {n} registros (corregido a 'Gendarmería').")
    if "TipoUrgencia" in df_crudo and (df_crudo["TipoUrgencia"] == "Urgencia Ambulatoria SUR").any():
        n = int((df_crudo["TipoUrgencia"] == "Urgencia Ambulatoria SUR").sum())
        hallazgos.append(f"'Urgencia Ambulatoria SUR' vs '(SUR)': {n} registros unificados.")
    for campo, etiqueta in [("Latitud", "latitud"), ("Longitud", "longitud")]:
        if campo in df_crudo:
            num = pd.to_numeric(df_crudo[campo], errors="coerce")
            invalidos = int(num.isna().sum())
            if invalidos:
                hallazgos.append(f"{invalidos} registros sin {etiqueta} válida (no aparecen en el mapa).")
    return hallazgos
