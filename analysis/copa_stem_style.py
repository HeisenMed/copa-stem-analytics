# -*- coding: utf-8 -*-
"""
====================================================================
 LA COPA STEM · Estilo visual reutilizable para matplotlib (EDA)
 Paleta oficial azul + morado, fondo oscuro. Espejo de theme/copaStemTheme.js
--------------------------------------------------------------------
 Importa esto en cualquier script de /analysis para no repetir colores
 ni helpers. Incluye selectores del MEJOR tipo de gráfico por dato:

   donut()        -> composición / parte-de-un-todo (pocas categorías)
   ranking_barh() -> rankings (muchas categorías, orden por valor)
   barras()       -> comparación nominal/ordinal (grado, nivel, estrato)
   stacked()      -> tablas cruzadas (p.ej. género por municipio)
====================================================================
"""
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import numpy as np
# Nota: no forzamos backend. En PyCharm verás ventanas interactivas; para
# render headless exporta MPLBACKEND=Agg antes de ejecutar.

# ----------------------------- PALETA -----------------------------
FONDO = "#0a0f16"
SUPERFICIE = "#111827"
AZUL = "#0ea5e9"
AZUL_CLARO = "#38bdf8"
MORADO = "#8b5cf6"
MORADO_CLARO = "#a78bfa"
TITULO = "#f8fafc"
TEXTO = "#e2e8f0"
TENUE = "#94a3b8"
GRID = "#334155"
EXITO = "#22c55e"
ALERTA = "#f59e0b"
PELIGRO = "#ef4444"

# Secuencia categórica: alterna azul/morado y derivados
SECUENCIA = ["#0ea5e9", "#8b5cf6", "#38bdf8", "#a78bfa", "#06b6d4",
             "#7c3aed", "#60a5fa", "#c084fc", "#22d3ee", "#818cf8"]

# Rampa SECUENCIAL azul -> indigo -> morado, para variables ORDINALES
# (Likert, niveles): el avance de color comunica el orden de la escala.
_CMAP = mcolors.LinearSegmentedColormap.from_list("copa_seq", ["#0ea5e9", "#6366f1", "#8b5cf6"])


def rampa(n):
    """n colores distinguibles en orden azul->morado para escalas ordinales."""
    return [mcolors.to_hex(_CMAP(i / max(n - 1, 1))) for i in range(n)]


def aplicar_tema():
    """Estilo global oscuro COPA STEM."""
    plt.style.use("dark_background")
    plt.rcParams.update({
        "figure.facecolor": FONDO,
        "axes.facecolor": FONDO,
        "savefig.facecolor": FONDO,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXTO,
        "axes.titlecolor": TITULO,
        "xtick.color": TENUE,
        "ytick.color": TENUE,
        "text.color": TEXTO,
        "grid.color": GRID,
        "grid.alpha": 0.30,
        "font.family": "DejaVu Sans",
        "axes.titleweight": "bold",
        "axes.titlesize": 14,
    })


def _estilo_ejes(ax):
    ax.set_facecolor(FONDO)
    for s in ax.spines.values():
        s.set_color(GRID)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    return ax


import re as _re

# Prefijos genéricos que no distinguen al colegio -> se quitan para etiquetas legibles
_PREFIJOS = _re.compile(
    r"^(i\.?\s*e\.?|instituci[oó]n\s+educativa|inst\.?|colegio|instituto)\s+",
    _re.IGNORECASE,
)


def nombre_corto(s: str, maxlen: int = 26) -> str:
    """Acorta nombres largos de colegio para que no se solapen en los ejes."""
    s = str(s).strip()
    corto = _PREFIJOS.sub("", s).strip() or s
    if len(corto) > maxlen:
        corto = corto[: maxlen - 1].rstrip() + "…"
    return corto


def figura_ranking(labels, values, titulo, xlabel="", fmt="{:.0f}", acortar=True):
    """Crea una FIGURA dedicada para un ranking: altura proporcional al nº de
    barras (≈0.5'' por barra) -> las etiquetas largas nunca se solapan."""
    if acortar:
        labels = [nombre_corto(l) for l in labels]
    alto = max(3.2, 0.52 * len(labels) + 1.2)
    fig, ax = plt.subplots(figsize=(11, alto))
    ranking_barh(ax, labels, values, titulo, xlabel, fmt)
    fig.tight_layout()
    return fig, ax


def boxplot_h(ax, stats, titulo, xlabel="Puntaje", acortar=True):
    """Boxplots horizontales a partir de [{label, whislo,q1,med,q3,whishi}]."""
    bxp_stats = [{
        "label": nombre_corto(s["label"]) if acortar else s["label"],
        "whislo": s["whislo"], "q1": s["q1"], "med": s["med"],
        "q3": s["q3"], "whishi": s["whishi"], "fliers": [],
    } for s in stats]
    bp = ax.bxp(bxp_stats, vert=False, showfliers=False, patch_artist=True)
    for i, box in enumerate(bp["boxes"]):
        box.set(facecolor=AZUL if i % 2 == 0 else MORADO, edgecolor=GRID)
    for grupo in ("whiskers", "caps"):
        for art in bp[grupo]:
            art.set_color(TENUE)
    for med in bp["medians"]:
        med.set_color(TITULO); med.set_linewidth(2)
    ax.set_title(titulo, color=TITULO)
    ax.set_xlabel(xlabel, color=TEXTO)
    ax.tick_params(labelsize=8)
    return _estilo_ejes(ax)


def histograma(ax, serie, titulo, linea=None, bins=range(0, 110, 10),
               xlabel="Puntaje", ylabel="Estudiantes"):
    """Histograma con la paleta y línea de referencia opcional (p.ej. aprobación)."""
    ax.hist(serie.dropna(), bins=bins, color=AZUL, edgecolor=TITULO, linewidth=1)
    if linea is not None:
        ax.axvline(linea, color=MORADO, ls="--", lw=2)
    ax.set_title(titulo, color=TITULO)
    ax.set_xlabel(xlabel, color=TEXTO)
    ax.set_ylabel(ylabel, color=TEXTO)
    return _estilo_ejes(ax)


def scatter_tiempo_puntaje(ax, df, col_t="tiempo_minutos", col_p="puntaje_obtenido",
                           col_flag="revisar", lim_t=120):
    """Dispersión tiempo vs puntaje resaltando el cuadrante a revisar."""
    flag = df[col_flag].fillna(False)
    ax.scatter(df.loc[~flag, col_t], df.loc[~flag, col_p], color=AZUL,
               alpha=0.5, edgecolor=GRID, label="Normal")
    ax.scatter(df.loc[flag, col_t], df.loc[flag, col_p], color=MORADO,
               alpha=0.95, edgecolor=TITULO, label="A revisar")
    ax.axvline(10, color=MORADO, ls="--", lw=2)
    ax.axhline(80, color=MORADO, ls="--", lw=2)
    ax.set_xlim(0, lim_t)
    ax.set_title("Tiempo vs Puntaje (cuadrante a revisar)", color=TITULO)
    ax.set_xlabel("Tiempo (min)", color=TEXTO); ax.set_ylabel("Puntaje", color=TEXTO)
    ax.legend(facecolor=SUPERFICIE, edgecolor=GRID, labelcolor=TEXTO)
    return _estilo_ejes(ax)


# ----------------------- HELPERS DE GRÁFICOS -----------------------
def donut(ax, labels, values, titulo, fmt_n=True):
    """Dona: ideal para COMPOSICIÓN con pocas categorías (≤~8)."""
    total = sum(values)
    def autop(p):
        return f"{p:.1f}%\n({int(round(p*total/100))})" if fmt_n else f"{p:.1f}%"
    ax.pie(
        values, labels=labels, autopct=autop, startangle=90,
        colors=SECUENCIA[:len(values)], pctdistance=0.78, labeldistance=1.05,
        wedgeprops={"edgecolor": FONDO, "linewidth": 2},
        textprops={"color": TEXTO, "fontsize": 9},
    )
    ax.add_artist(plt.Circle((0, 0), 0.55, fc=FONDO))
    ax.set_title(titulo, color=TITULO)
    return ax


def ranking_barh(ax, labels, values, titulo, xlabel="", fmt="{:.0f}"):
    """Barras horizontales ordenadas: ideal para RANKINGS."""
    y = np.arange(len(labels))
    colores = [AZUL if i % 2 == 0 else MORADO for i in range(len(labels))]
    bars = ax.barh(y, values, color=colores, height=0.68)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9, color=TEXTO)
    ax.invert_yaxis()
    vmax = max(values) if len(values) else 1
    for b in bars:
        ax.text(b.get_width() + vmax * 0.01, b.get_y() + b.get_height() / 2,
                fmt.format(b.get_width()), va="center", color=TITULO,
                fontweight="bold", fontsize=9)
    ax.set_xlim(0, vmax * 1.15)
    ax.set_xlabel(xlabel, color=TEXTO)
    ax.set_title(titulo, color=TITULO)
    return _estilo_ejes(ax)


def barras(ax, labels, values, titulo, ylabel="", color=AZUL, destacar=None,
           colores=None):
    """Barras verticales: comparación nominal/ordinal.
    `destacar`=índice morado; `colores`=lista por barra (p.ej. rampa ordinal)."""
    x = np.arange(len(labels))
    if colores is None:
        colores = [MORADO if (destacar is not None and i == destacar) else color
                   for i in range(len(labels))]
    bars = ax.bar(x, values, color=colores, width=0.6,
                  edgecolor=TITULO, linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([str(l) for l in labels], color=TEXTO)
    vmax = max(values) if len(values) else 1
    for b in bars:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + vmax * 0.02,
                f"{b.get_height():.0f}" if float(b.get_height()).is_integer()
                else f"{b.get_height():.1f}",
                ha="center", color=TITULO, fontweight="bold", fontsize=10)
    ax.set_ylim(0, vmax * 1.18)
    ax.set_ylabel(ylabel, color=TEXTO)
    ax.set_title(titulo, color=TITULO)
    return _estilo_ejes(ax)


def barras_h(ax, labels, values, titulo, xlabel="", colores=None, fmt="{:.0f}"):
    """Barras HORIZONTALES respetando el orden dado (no ordena por valor).
    Ideal para escalas ordinales con etiquetas largas (no se solapan)."""
    y = np.arange(len(labels))
    if colores is None:
        colores = [AZUL if i % 2 == 0 else MORADO for i in range(len(labels))]
    bars = ax.barh(y, values, color=colores, height=0.7,
                   edgecolor=TITULO, linewidth=0.6)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, color=TEXTO, fontsize=10)
    ax.invert_yaxis()  # primer elemento arriba
    vmax = max(values) if len(values) else 1
    for b in bars:
        ax.text(b.get_width() + vmax * 0.01, b.get_y() + b.get_height() / 2,
                fmt.format(b.get_width()), va="center", color=TITULO,
                fontweight="bold", fontsize=10)
    ax.set_xlim(0, vmax * 1.15)
    ax.set_xlabel(xlabel, color=TEXTO)
    ax.set_title(titulo, color=TITULO)
    return _estilo_ejes(ax)


def stacked(ax, index_labels, series_dict, titulo, ylabel="Estudiantes"):
    """Barras apiladas para TABLAS CRUZADAS (categoría x grupo)."""
    x = np.arange(len(index_labels))
    abajo = np.zeros(len(index_labels))
    for i, (nombre, vals) in enumerate(series_dict.items()):
        vals = np.array(vals, dtype=float)
        ax.bar(x, vals, bottom=abajo, label=nombre,
               color=SECUENCIA[i % len(SECUENCIA)], edgecolor=FONDO, width=0.6)
        abajo += vals
    ax.set_xticks(x)
    ax.set_xticklabels(index_labels, color=TEXTO)
    ax.set_ylabel(ylabel, color=TEXTO)
    ax.set_title(titulo, color=TITULO)
    ax.legend(facecolor=SUPERFICIE, edgecolor=GRID, labelcolor=TEXTO, fontsize=9)
    return _estilo_ejes(ax)


def guardar(fig, ruta):
    fig.savefig(ruta, dpi=130, bbox_inches="tight", facecolor=FONDO)
    plt.close(fig)
