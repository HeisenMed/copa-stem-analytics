# -*- coding: utf-8 -*-
"""
====================================================================
 COPA STEM · RESULTADOS POR COLEGIO (comparativa global)
--------------------------------------------------------------------
 Top colegios por promedio, distribución por colegio y dispersión
 tiempo vs puntaje. Paleta web + datos limpios del ETL.
 Genera PNG en analysis/figuras/resultados_colegio/.
====================================================================
"""
import matplotlib.pyplot as plt

import copa_stem_style as cs
import copa_stem_data as datos

cs.aplicar_tema()
OUT = datos.carpeta("resultados_colegio")
ins, res, pres = datos.cargar()

# ------------------------------------------------------------------
# 1) Top 15 colegios por promedio (ranking dedicado, nombres cortos)
# ------------------------------------------------------------------
prom = (pres.groupby("institucion_educativa")["puntaje_obtenido"].mean()
        .sort_values(ascending=False).head(15))
fig, _ = cs.figura_ranking(list(prom.index), list(prom.values),
                           "Top 15 colegios por promedio", "Promedio", fmt="{:.1f}")
cs.guardar(fig, OUT / "01_top_promedio.png")

# ------------------------------------------------------------------
# 2) Distribución de puntajes por colegio (boxplot horizontal)
# ------------------------------------------------------------------
orden = pres.groupby("institucion_educativa")["puntaje_obtenido"].median().sort_values(ascending=False).index
stats = []
for nombre in orden:
    d = pres[pres["institucion_educativa"] == nombre]["puntaje_obtenido"].dropna()
    q1, med, q3 = d.quantile([.25, .5, .75])
    stats.append({"label": nombre, "whislo": d.min(), "q1": q1, "med": med,
                  "q3": q3, "whishi": d.max()})
fig, ax = plt.subplots(figsize=(11, max(4, 0.5 * len(stats) + 1)))
cs.boxplot_h(ax, stats, "Distribución de puntajes por colegio")
fig.tight_layout()
cs.guardar(fig, OUT / "02_boxplot_colegio.png")

# ------------------------------------------------------------------
# 3) Tiempo vs puntaje (cuadrante a revisar)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 6))
cs.scatter_tiempo_puntaje(ax, pres)
cs.guardar(fig, OUT / "03_tiempo_vs_puntaje.png")

# ------------------------------------------------------------------
# 4) PANEL 2x2 RESUMEN POR COLEGIO  (informe para el rector)
#    Promedio (colegio vs general) · Distribución (boxplot) ·
#    Histograma de puntajes · % sospechosos.  Un PNG por colegio.
# ------------------------------------------------------------------
# Criterio "sospechoso" para este panel resumen: puntaje alto en poco
# tiempo. (El flag oficial del ETL `revisar` es más estricto: <10 min.)
T_SOSP_MIN = 30      # minutos
P_SOSP_PUNTAJE = 80  # puntaje

OUT_PANEL = datos.carpeta("panel_colegio")
promedio_general = pres["puntaje_obtenido"].mean()


def _box_vertical(ax, serie, titulo):
    """Boxplot vertical de un colegio con la paleta COPA STEM."""
    bp = ax.boxplot(
        serie.dropna(), patch_artist=True, widths=0.5,
        boxprops=dict(facecolor=cs.AZUL, color=cs.GRID),
        medianprops=dict(color=cs.MORADO, linewidth=2),
        whiskerprops=dict(color=cs.TENUE),
        capprops=dict(color=cs.TENUE),
        flierprops=dict(markeredgecolor=cs.TENUE, marker="o", markersize=4),
    )
    ax.set_title(titulo, color=cs.TITULO, fontweight="bold")
    ax.set_ylabel("Puntaje", color=cs.TEXTO)
    ax.set_xticks([])
    return cs._estilo_ejes(ax)


for colegio in sorted(pres["institucion_educativa"].dropna().unique()):
    sub = pres[pres["institucion_educativa"] == colegio]
    puntajes = sub["puntaje_obtenido"].dropna()
    if puntajes.empty:
        continue

    promedio = puntajes.mean()
    sospechosos = (sub["tiempo_minutos"] < T_SOSP_MIN) & (sub["puntaje_obtenido"] > P_SOSP_PUNTAJE)
    pct_sosp = sospechosos.mean() * 100
    slug = sub["colegio_slug"].iloc[0]

    fig, axs = plt.subplots(2, 2, figsize=(12, 8))
    fig.suptitle(
        f"{cs.nombre_corto(colegio, 60)}   ·   n={len(sub)}  ·  presentaron",
        fontsize=15, fontweight="bold", color=cs.TITULO,
    )

    # 1. Promedio: colegio vs general
    ax = axs[0, 0]
    barras = ax.bar(
        ["Colegio", "General"], [promedio, promedio_general],
        color=[cs.AZUL, cs.MORADO], width=0.55, edgecolor=cs.TITULO, linewidth=0.8,
    )
    for b in barras:
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 1.5,
                f"{b.get_height():.1f}", ha="center", color=cs.TITULO,
                fontweight="bold", fontsize=11)
    ax.axhline(promedio_general, color=cs.MORADO, ls="--", lw=1, alpha=0.6)
    ax.set_ylim(0, max(promedio, promedio_general) * 1.25)
    ax.set_ylabel("Promedio", color=cs.TEXTO)
    dif = promedio - promedio_general
    signo = "+" if dif >= 0 else ""
    ax.set_title(f"Promedio del colegio  ({signo}{dif:.1f} vs general)",
                 color=cs.TITULO, fontweight="bold")
    cs._estilo_ejes(ax)

    # 2. Distribución (boxplot)
    _box_vertical(axs[0, 1], puntajes, "Distribución de puntajes")

    # 3. Histograma de puntajes (línea de aprobación en 60)
    cs.histograma(axs[1, 0], puntajes, "Histograma de puntajes", linea=60)

    # 4. % sospechosos
    ax = axs[1, 1]
    color_sosp = cs.PELIGRO if pct_sosp >= 10 else (cs.ALERTA if pct_sosp > 0 else cs.MORADO)
    b = ax.bar(["Sospechosos"], [pct_sosp], color=color_sosp, width=0.5,
               edgecolor=cs.TITULO, linewidth=0.8)[0]
    ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2,
            f"{pct_sosp:.1f}%", ha="center", color=cs.TITULO,
            fontweight="bold", fontsize=12)
    ax.set_ylim(0, 100)
    ax.set_ylabel("% de estudiantes", color=cs.TEXTO)
    ax.set_title(f"% sospechosos  (<{T_SOSP_MIN} min y >{P_SOSP_PUNTAJE} pts)",
                 color=cs.TITULO, fontweight="bold")
    cs._estilo_ejes(ax)

    fig.tight_layout(rect=(0, 0, 1, 0.96))
    cs.guardar(fig, OUT_PANEL / f"{slug}.png")

print("OK · figuras en:", OUT)
for p in sorted(OUT.glob("*.png")):
    print("  -", p.name)
print("OK · paneles por colegio en:", OUT_PANEL)
for p in sorted(OUT_PANEL.glob("*.png")):
    print("  -", p.name)
