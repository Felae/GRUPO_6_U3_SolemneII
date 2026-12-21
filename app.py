"""
app.py - Aplicación web (Streamlit)
===================================
Explorador de la Red de Establecimientos de Salud de Chile.

Los datos se descargan en vivo desde la API REST de datos.gob.cl
(endpoint `datastore_search`, método GET) y se analizan con pandas.

Ejecutar localmente:
    pip install -r requirements.txt
    streamlit run app.py
"""

import re

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

import api_client as api
import graficos as gr
import procesamiento as pr

# ----------------------------------------------------------------------------
# Configuración general de la página
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="Red de Salud de Chile | DataViz Python",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.6rem;}

div[data-testid="stMetric"] {
    background: #f5f8fc;
    border-radius: 10px;
    padding: 10px 14px;
    border: 1px solid #e3ebf5;
}

div[data-testid="stMetric"] * {
    color: #1f2937 !important;
}

.hallazgo {
    background: #f5f8fc;
    color: #1f2937;
    border-left: 4px solid #257de0;
    padding: 10px 14px;
    border-radius: 6px;
    margin-bottom: 8px;
}
    </style>
    """,
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# Carga de datos (con caché para no consultar la API en cada interacción)
# ----------------------------------------------------------------------------
@st.cache_data(ttl=60 * 60 * 6, show_spinner=False)
def cargar_datos():
    """Descarga los datos desde la API (GET) y los limpia. Se guarda en caché 6 h."""
    registros, _ = api.obtener_registros()
    crudo = pr.construir_dataframe(registros)
    limpio = pr.limpiar_datos(crudo)
    return crudo, limpio


@st.cache_data(ttl=60 * 60 * 6, show_spinner=False)
def cargar_metadatos():
    try:
        return api.obtener_metadatos()
    except api.ErrorAPI:
        return {}


def mostrar(figura):
    """Muestra una figura de matplotlib y libera la memoria que ocupa."""
    st.pyplot(figura)
    plt.close(figura)


def fmt(n) -> str:
    """Formato chileno de miles: 5.887"""
    return f"{int(n):,}".replace(",", ".")


# ----------------------------------------------------------------------------
# Encabezado
# ----------------------------------------------------------------------------
st.title("🏥 Red de Establecimientos de Salud de Chile")
st.caption("Proyecto Final DataViz Python · Datos en vivo desde la API de datos.gob.cl "
           "(Ministerio de Salud · DEIS) · Grupo 6 · U3 S13")

with st.spinner("Consultando la API de datos.gob.cl…"):
    try:
        df_crudo, df = cargar_datos()
    except (api.ErrorAPI, ValueError) as error:
        st.error(f"⚠️ No se pudieron obtener los datos. {error}")
        st.info("Revisa tu conexión a Internet y vuelve a intentarlo.")
        if st.button("🔄 Reintentar"):
            st.cache_data.clear()
            st.rerun()
        st.stop()

meta = cargar_metadatos()

# ----------------------------------------------------------------------------
# Barra lateral: filtros interactivos
# ----------------------------------------------------------------------------
st.sidebar.header("🔎 Filtros")
st.sidebar.caption("Todos los gráficos, el mapa y la tabla responden a estos filtros.")

estados = sorted(df["estado"].unique())
estado_sel = st.sidebar.multiselect("Estado de funcionamiento", estados,
                                    default=["Vigente"] if "Vigente" in estados else estados)

regiones_disp = [r for r in pr.ORDEN_REGIONES if r in set(df["region"].dropna())]
regiones_sel = st.sidebar.multiselect("Región (norte → sur)", regiones_disp,
                                      placeholder="Todas las regiones")

# Las comunas disponibles dependen de las regiones elegidas (filtro en cascada)
base_comunas = df[df["region"].isin(regiones_sel)] if regiones_sel else df
comunas_sel = st.sidebar.multiselect(
    "Comuna", sorted(base_comunas["comuna"].unique()), placeholder="Todas las comunas")

sistemas_sel = st.sidebar.multiselect("Sistema de salud", sorted(df["sistema"].unique()),
                                      placeholder="Todos")
tipos_sel = st.sidebar.multiselect("Tipo de establecimiento", sorted(df["tipo"].unique()),
                                   placeholder="Todos los tipos")
complejidad_sel = st.sidebar.multiselect("Nivel de complejidad",
                                         sorted(df["complejidad"].unique()), placeholder="Todos")
urgencia_sel = st.sidebar.radio(
    "¿Tiene servicio de urgencia?",
    ["Todos", "Sí", "No", "No Aplica", "Sin información"],
    horizontal=False
)
texto = st.sidebar.text_input("Buscar por nombre", placeholder="Ej: Hospital, CESFAM, Alemana…")


def aplicar_filtros(datos: pd.DataFrame) -> pd.DataFrame:
    """Devuelve el subconjunto de datos que cumple con los filtros elegidos."""
    m = pd.Series(True, index=datos.index)
    if estado_sel:
        m &= datos["estado"].isin(estado_sel)
    if regiones_sel:
        m &= datos["region"].isin(regiones_sel)
    if comunas_sel:
        m &= datos["comuna"].isin(comunas_sel)
    if sistemas_sel:
        m &= datos["sistema"].isin(sistemas_sel)
    if tipos_sel:
        m &= datos["tipo"].isin(tipos_sel)
    if complejidad_sel:
        m &= datos["complejidad"].isin(complejidad_sel)
    if urgencia_sel != "Todos":
        m &= datos["urgencia"] == urgencia_sel
    if texto.strip():
        m &= datos["nombre"].fillna("").str.contains(texto.strip(), case=False, regex=False)
    return datos[m]


dff = aplicar_filtros(df)

st.sidebar.divider()
st.sidebar.metric("Registros seleccionados", fmt(len(dff)))
st.sidebar.caption(f"de {fmt(len(df))} registros recibidos desde la API")
if meta.get("ultima_modificacion"):
    st.sidebar.caption(f"Última actualización del conjunto en datos.gob.cl: "
                       f"{meta['ultima_modificacion'][:10]}")
if st.sidebar.button("🔄 Volver a consultar la API"):
    st.cache_data.clear()
    st.rerun()

if dff.empty:
    st.warning("Ningún establecimiento cumple con los filtros elegidos. Prueba quitando alguno.")
    st.stop()

# ----------------------------------------------------------------------------
# Indicadores clave
# ----------------------------------------------------------------------------
k = pr.indicadores(dff)
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Establecimientos", fmt(k["total"]))
c2.metric(f"Públicos · {k['pct_publico']:.1f}%", fmt(k["publicos"]))
c3.metric(f"Privados · {100 * k['privados'] / k['total']:.1f}%", fmt(k["privados"]))
c4.metric(f"Con urgencia · {k['pct_urgencia']:.1f}%", fmt(k["con_urgencia"]))
c5.metric("Comunas con registros", fmt(k["comunas"]))

# ----------------------------------------------------------------------------
# Pestañas
# ----------------------------------------------------------------------------
tab_pan, tab_mapa, tab_comp, tab_evo, tab_datos, tab_cal, tab_info = st.tabs([
    "📊 Panorama", "🗺️ Mapa", "⚖️ Comparar", "📈 Evolución",
    "📋 Explorar datos", "🧹 Calidad de datos", "ℹ️ Acerca de"])

# --- Panorama ----------------------------------------------------------------
with tab_pan:
    st.subheader("¿Dónde están y qué tipo de establecimientos son?")

    # Hallazgos calculados automáticamente sobre los datos filtrados
    por_region = pr.conteo_por(dff, "region")
    por_tipo = pr.conteo_por(dff, "tipo", top=10)
    hallazgos = []
    if len(por_region) > 1:
        r_max = por_region.idxmax()
        hallazgos.append(f"**{r_max}** concentra la mayor cantidad: {fmt(por_region.max())} "
                         f"establecimientos ({100 * por_region.max() / len(dff):.1f}%).")
    tipo_top = pr.conteo_por(dff, "tipo").idxmax()
    n_tipo = pr.conteo_por(dff, "tipo").max()
    hallazgos.append(f"El tipo más frecuente es **{tipo_top}** con {fmt(n_tipo)} "
                     f"({100 * n_tipo / len(dff):.1f}%).")
    hallazgos.append(f"Solo **{fmt(k['alta'])}** establecimientos ({100 * k['alta'] / len(dff):.1f}%) "
                     "son de **alta complejidad**.")
    for h in hallazgos:
        h = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", h)   # negrita markdown -> HTML
        st.markdown(f"<div class='hallazgo'>💡 {h}</div>", unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        if len(por_region) > 1:
            mostrar(gr.barras_horizontales(por_region, "Establecimientos por región"))
        else:
            mostrar(gr.barras_horizontales(pr.conteo_por(dff, "comuna", top=12),
                                             "Establecimientos por comuna"))
    with col_b:
        mostrar(gr.barras_horizontales(por_tipo, "Tipos de establecimiento (top 10)"))

    col_c, col_d = st.columns([1, 1.4])
    with col_c:
        mostrar(gr.dona(pr.conteo_por(dff, "sistema"), "Sistema de salud"))
    with col_d:
        orden_cx = ["Alta Complejidad", "Mediana Complejidad", "Baja Complejidad",
                    "No Aplica", pr.SIN_INFO]
        cx = pr.conteo_por(dff, "complejidad")
        cx = cx.reindex([c for c in orden_cx if c in cx.index])
        mostrar(gr.barras_horizontales(cx, "Nivel de complejidad"))

# --- Mapa --------------------------------------------------------------------
with tab_mapa:
    st.subheader("Mapa de establecimientos")
    geo = dff.dropna(subset=["lat", "lon"]).copy()
    geo["color"] = geo["sistema"].map(gr.COLORES_SISTEMA).fillna(gr.GRIS)
    st.markdown("<span style='color:#257de0'>●</span> Público &nbsp;&nbsp;"
                "<span style='color:#f47230'>●</span> Privado &nbsp;&nbsp;"
                "<span style='color:#00b894'>●</span> FFAA y de Orden &nbsp;&nbsp;"
                "<span style='color:#b4b4b4'>●</span> Otros", unsafe_allow_html=True)
    st.map(geo, latitude="lat", longitude="lon", color="color", size=40)
    sin_coord = len(dff) - len(geo)
    st.caption(f"Se muestran {fmt(len(geo))} establecimientos con coordenadas válidas"
               + (f"; {fmt(sin_coord)} no tienen ubicación registrada." if sin_coord else "."))

# --- Comparar ----------------------------------------------------------------
with tab_comp:
    st.subheader("Comparar regiones")
    VARIABLES = {"sistema": "Sistema de salud", "complejidad": "Nivel de complejidad",
                 "urgencia": "Servicio de urgencia", "nivel_atencion": "Nivel de atención"}
    variable = st.selectbox("Variable a comparar", list(VARIABLES),
                            format_func=VARIABLES.get)
    en_pct = st.toggle("Mostrar en porcentaje (por fila)", value=True)
    tabla = pr.tabla_cruzada(dff, "region", variable, porcentaje=en_pct)
    tabla = tabla.loc[[r for r in pr.ORDEN_REGIONES if r in tabla.index]]

    if variable == "sistema":
        with st.columns([3, 1])[0]:
            mostrar(gr.barras_apiladas_pct(pr.tabla_cruzada(dff, "region", "sistema", True)
                                         .loc[tabla.index], "Composición público / privado por región"))
    st.dataframe(tabla.style.format("{:.1f}%" if en_pct else "{:,.0f}")
                 .background_gradient(cmap="Blues", axis=None))

    st.divider()
    st.markdown("**Cara a cara entre dos regiones**")
    opciones = [r for r in pr.ORDEN_REGIONES if r in set(df["region"].dropna())]
    ca, cb = st.columns(2)
    r1 = ca.selectbox("Región A", opciones, index=opciones.index("Metropolitana")
                      if "Metropolitana" in opciones else 0)
    r2 = cb.selectbox("Región B", opciones, index=opciones.index("Biobío")
                      if "Biobío" in opciones else min(1, len(opciones) - 1))
    base_cmp = df[df["estado"].isin(estado_sel)] if estado_sel else df
    for col_ui, reg in [(ca, r1), (cb, r2)]:
        ki = pr.indicadores(base_cmp[base_cmp["region"] == reg])
        col_ui.metric("Establecimientos", fmt(ki["total"]))
        col_ui.metric("% público", f"{ki['pct_publico']:.1f}%")
        col_ui.metric("Con urgencia", fmt(ki["con_urgencia"]))
        col_ui.metric("Alta complejidad", fmt(ki["alta"]))
    st.caption("La comparación usa solo el filtro de estado, para que ambas regiones "
               "se midan con la misma regla.")

# --- Evolución ---------------------------------------------------------------
with tab_evo:
    st.subheader("¿Cuándo comenzaron a funcionar?")
    desde = st.slider("Mostrar desde el año", 1950, 2020, 1990, step=5)
    serie = pr.aperturas_por_anio(dff, desde=desde)
    con_fecha = int(dff["anio_inicio"].notna().sum())
    if serie.empty:
        st.info("Los establecimientos filtrados no tienen fecha de inicio registrada.")
    else:
        mostrar(gr.linea_temporal(serie, "Establecimientos según año de inicio de funcionamiento"))
    st.caption(f"Solo {fmt(con_fecha)} de {fmt(len(dff))} establecimientos "
               f"({100 * con_fecha / len(dff):.1f}%) informan fecha de inicio; "
               "el gráfico considera además el año mínimo seleccionado y no representa "
               "necesariamente la evolución de toda la red.")

# --- Explorar datos ----------------------------------------------------------
with tab_datos:
    st.subheader("Tabla de establecimientos")
    columnas_tabla = {
        "nombre": "Nombre", "tipo": "Tipo", "sistema": "Sistema", "region": "Región",
        "comuna": "Comuna", "direccion": "Dirección", "complejidad": "Complejidad",
        "urgencia": "Urgencia", "tipo_urgencia": "Tipo de urgencia", "telefono": "Teléfono",
        "estado": "Estado", "codigo": "Código DEIS",
    }
    elegidas = st.multiselect("Columnas a mostrar", list(columnas_tabla.values()),
                              default=["Nombre", "Tipo", "Sistema", "Región", "Comuna",
                                       "Complejidad", "Urgencia"])
    vista = dff[list(columnas_tabla)].rename(columns=columnas_tabla)
    st.dataframe(vista[elegidas] if elegidas else vista,
                 hide_index=True, height=440)
    st.download_button("⬇️ Descargar selección (CSV)",
                       vista.to_csv(index=False).encode("utf-8-sig"),
                       file_name="establecimientos_filtrados.csv", mime="text/csv")

    st.markdown("**Comunas con más establecimientos**")
    st.dataframe(pr.ranking_comunas(dff, 15), hide_index=True)

# --- Calidad de datos --------------------------------------------------------
with tab_cal:
    st.subheader("Calidad del conjunto de datos")
    st.write("Antes de analizar, se revisaron vacíos e inconsistencias en los datos "
             "originales entregados por la API (sin filtros).")
    c_a, c_b, c_c = st.columns(3)
    c_a.metric("Registros recibidos", fmt(len(df_crudo)))
    c_b.metric("Columnas recibidas", fmt(df_crudo.shape[1]))
    c_c.metric("Cerrados (excluidos por defecto)", fmt((df["estado"] == "Cerrado").sum()))
    st.markdown("**Inconsistencias detectadas y corregidas**")
    for linea in pr.inconsistencias(df_crudo):
        st.markdown(f"- {linea}")
    st.markdown("**Porcentaje de campos vacíos**")
    st.dataframe(pr.reporte_calidad(df_crudo).style.format({"% vacíos": "{:.1f}%"}).bar(subset=["% vacíos"], color="#a9c9ef",
                                                         vmin=0, vmax=100), hide_index=True)

# --- Acerca de ---------------------------------------------------------------
with tab_info:
    st.subheader("Acerca del proyecto")
    st.markdown(f"""
**Objetivo.** Explorar cómo se distribuye la red de establecimientos de salud en Chile
(cantidad, tipo, sistema público o privado, complejidad y acceso a urgencia) usando datos
abiertos del Estado.

**Fuente.** {meta.get('titulo', 'Establecimientos de Salud')} — {meta.get('institucion', 'Ministerio de Salud')}.
Licencia: {meta.get('licencia', 'Creative Commons CCZero')}.
Actualización: mensual.

**Cómo se obtienen los datos.** Petición `GET` a la API REST de datos.gob.cl:
```
{api.ENDPOINT_DATASTORE}?resource_id={api.ID_RECURSO}&limit={api.TAMANO_PAGINA}&offset=0
```
La respuesta llega en JSON y se recorre por páginas de {api.TAMANO_PAGINA} registros
hasta completar el total.

**Tecnologías.** Python · requests · json · pandas · matplotlib · Streamlit.

**Equipo - Grupo 6.** Anne Navarro Marín, Cristian Peña Garrido,
Félix Horta Barrera y Francesca Ibarra Valderrama.

**Cómo usar la app.** Elige filtros en la barra lateral; todas las pestañas se actualizan.
En *Comparar* puedes cambiar la variable y enfrentar dos regiones; en *Explorar datos*
puedes descargar la selección en CSV.
""")
