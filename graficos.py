"""
graficos.py
-----------
Funciones de visualización con matplotlib. Cada función recibe datos ya
procesados y devuelve una figura (matplotlib.figure.Figure) lista para
mostrarse con st.pyplot().

Paleta: colores categóricos con orden fijo, validados para daltonismo.
"""

import matplotlib

matplotlib.use("Agg")  # backend sin ventana (necesario en servidores)
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import pandas as pd

# --- Estilo común ------------------------------------------------------------
AZUL = "#257de0"       # serie principal / Público
NARANJO = "#f47230"    # Privado
AQUA = "#00b894"       # tercera categoría
GRIS = "#b4b4b4"       # "Otros" / sin información
TEXTO = "#191919"
TEXTO_2 = "#666666"
GRILLA = "#e6e6e6"

COLORES_SISTEMA = {"Público": AZUL, "Privado": NARANJO,
                   "Fuerzas Armadas y de Orden (FFAA)": AQUA}

plt.rcParams.update({
    "font.size": 11,
    "axes.edgecolor": GRILLA,
    "axes.labelcolor": TEXTO_2,
    "xtick.color": TEXTO_2,
    "ytick.color": TEXTO,
    "axes.titleweight": "bold",
    "axes.titlesize": 12,
    "axes.titlecolor": TEXTO,
    "figure.dpi": 110,
})


def _limpiar_ejes(ax, eje_valor: str = "x"):
    """Quita bordes innecesarios y deja una grilla suave en el eje de valores."""
    for lado in ["top", "right", "left", "bottom"]:
        ax.spines[lado].set_visible(False)
    ax.grid(axis=eje_valor, color=GRILLA, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)
    formato = mticker.FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", "."))
    eje = ax.xaxis if eje_valor == "x" else ax.yaxis
    eje.set_major_locator(mticker.MaxNLocator(integer=True, min_n_ticks=1))
    eje.set_major_formatter(formato)


def _fmt(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def barras_horizontales(serie: pd.Series, titulo: str, color: str = AZUL,
                        etiqueta_x: str = "N° de establecimientos",
                        resaltar: str | None = None):
    """
    Gráfico de barras horizontales (una sola serie) con el valor escrito al
    final de cada barra. Ideal para categorías con nombres largos.
    """
    serie = serie[::-1]  # la primera categoría queda arriba
    alto = max(2.5, 0.38 * len(serie) + 1.0)
    fig, ax = plt.subplots(figsize=(8, alto))
    colores = [GRIS if idx == "Otros" else color for idx in serie.index]
    if resaltar is not None:
        colores = [color if idx == resaltar else "#a9c9ef" for idx in serie.index]
    barras = ax.barh([str(i) for i in serie.index], serie.values, color=colores, height=0.68)
    maximo = serie.max() if len(serie) else 0
    for barra, valor in zip(barras, serie.values):
        ax.text(barra.get_width() + maximo * 0.01, barra.get_y() + barra.get_height() / 2,
                _fmt(valor), va="center", fontsize=9, color=TEXTO)
    ax.set_xlim(0, maximo * 1.12 if maximo else 1)
    ax.set_title(titulo, loc="left")
    ax.set_xlabel(etiqueta_x)
    _limpiar_ejes(ax, "x")
    fig.tight_layout()
    return fig


def barras_apiladas_pct(tabla_pct: pd.DataFrame, titulo: str):
    """
    Barras horizontales 100 % apiladas (por ejemplo: % público / privado por
    región). Las categorías fuera de la paleta se agrupan en 'Otros'.
    """
    principales = [c for c in COLORES_SISTEMA if c in tabla_pct.columns]
    tabla = tabla_pct[principales].copy()
    resto = tabla_pct.drop(columns=principales).sum(axis=1)
    if resto.sum() > 0:
        tabla["Otros"] = resto
    tabla = tabla.iloc[::-1]

    alto = max(2.5, 0.38 * len(tabla) + 1.4)
    fig, ax = plt.subplots(figsize=(8, alto))
    izquierda = pd.Series(0.0, index=tabla.index)
    for col in tabla.columns:
        color = COLORES_SISTEMA.get(col, GRIS)
        nombre = "FFAA y de Orden" if col.startswith("Fuerzas") else col
        ax.barh([str(i) for i in tabla.index], tabla[col], left=izquierda,
                color=color, height=0.68, label=nombre, edgecolor="white", linewidth=1.5)
        izquierda += tabla[col]
    # Etiqueta del % público dentro de la primera barra
    if "Público" in tabla.columns:
        for i, valor in enumerate(tabla["Público"]):
            if valor >= 12:
                ax.text(2, i, f"{valor:.0f}%", va="center", color="white", fontsize=8.5,
                        fontweight="bold")
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(mticker.PercentFormatter())
    ax.set_title(titulo, loc="left")
    for lado in ["top", "right", "left", "bottom"]:
        ax.spines[lado].set_visible(False)
    ax.tick_params(length=0)
    ax.legend(ncol=4, loc="upper left", bbox_to_anchor=(0, -0.06), frameon=False, fontsize=9)
    fig.tight_layout()
    return fig


def linea_temporal(serie: pd.Series, titulo: str):
    """Serie de tiempo (aperturas por año) con el máximo destacado."""
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(serie.index, serie.values, color=AZUL, linewidth=2)
    ax.fill_between(serie.index, serie.values, color=AZUL, alpha=0.08)
    if len(serie):
        anio_max = serie.idxmax()
        ax.scatter([anio_max], [serie.max()], s=40, color=AZUL, zorder=3,
                   edgecolor="white", linewidth=1.5)
        ax.annotate(f"{anio_max}: {_fmt(serie.max())}", (anio_max, serie.max()),
                    textcoords="offset points", xytext=(6, 6), fontsize=9, color=TEXTO)
    ax.set_title(titulo, loc="left")
    ax.set_ylabel("Establecimientos")
    ax.xaxis.set_major_locator(mticker.MaxNLocator(integer=True))
    _limpiar_ejes(ax, "y")
    ax.tick_params(axis="x", colors=TEXTO_2)
    fig.tight_layout()
    return fig


def dona(serie: pd.Series, titulo: str):
    """Gráfico de anillo para pocas categorías (máximo 3 + Otros)."""
    serie = serie.copy()
    if len(serie) > 3:
        serie = pd.concat([serie.iloc[:3], pd.Series({"Otros": serie.iloc[3:].sum()})])
    paleta_dona = {
        **COLORES_SISTEMA,
        "No Aplica": "#8b5cf6",
        "Sin información": "#64748b",
        "Gendarmería": "#a16207",
        "Otros": GRIS
    }

    colores = [
        paleta_dona.get(i, ["#db2777", "#0f766e", "#a21caf", "#854d0e"][k])
        for k, i in enumerate(serie.index)
    ]
    fig, ax = plt.subplots(figsize=(4.2, 4.2))
    ax.pie(serie.values, colors=colores, startangle=90, counterclock=False,
           wedgeprops={"width": 0.36, "edgecolor": "white", "linewidth": 2})
    total = serie.sum()
    ax.text(0, 0.06, _fmt(total), ha="center", va="center", fontsize=16, fontweight="bold")
    ax.text(0, -0.16, "establecimientos", ha="center", va="center", fontsize=8.5, color=TEXTO_2)
    etiquetas = [f"{('FFAA y de Orden' if str(i).startswith('Fuerzas') else i)}  "
                 f"{100 * v / total:.1f}%" for i, v in serie.items()]
    ax.legend(etiquetas, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=2,
              frameon=False, fontsize=8.5)
    ax.set_title(titulo, loc="left")
    fig.tight_layout()
    return fig
