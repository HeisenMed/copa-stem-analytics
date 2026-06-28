# -*- coding: utf-8 -*-
"""
====================================================================
 COPA STEM · EDA DE RESULTADOS (rendimiento e integridad)
--------------------------------------------------------------------
 Paleta web + datos limpios del ETL. Rankings por colegio en figuras
 dedicadas (nombres cortos, sin solapamiento). Genera PNG en
 analysis/figuras/resultados_eda/.
====================================================================
"""
import matplotlib.pyplot as plt

import copa_stem_style as cs
import copa_stem_data as datos

cs.aplicar_tema()
OUT = datos.carpeta("resultados_eda")
ins, res, pres = datos.cargar()

# ------------------------------------------------------------------
# RANKINGS POR COLEGIO (cada uno en su propia figura, altura adaptativa)
# ------------------------------------------------------------------
prom = pres.groupby("institucion_educativa")["puntaje_obtenido"].mean().sort_values(ascending=False)
fig, _ = cs.figura_ranking(list(prom.index), list(prom.values),
                           "Promedio por colegio", "Promedio", fmt="{:.1f}")
cs.guardar(fig, OUT / "01_promedio_colegio.png")

sob = pres.groupby("institucion_educativa")["sobresaliente"].mean().mul(100).sort_values(ascending=False)
fig, _ = cs.figura_ranking(list(sob.index), list(sob.values),
                           "% Estudiantes sobresalientes (≥80)", "%", fmt="{:.1f}")
cs.guardar(fig, OUT / "02_sobresalientes.png")

rg = res.groupby("institucion_educativa")["indice_riesgo"].mean().sort_values(ascending=False)
rg = rg[rg > 0]
fig, _ = cs.figura_ranking(list(rg.index), list(rg.values),
                           "Índice de riesgo promedio por colegio", "Índice", fmt="{:.2f}")
cs.guardar(fig, OUT / "03_riesgo.png")

# ------------------------------------------------------------------
# DISTRIBUCIONES (boxplot colegio/grado, histograma) + DISPERSIÓN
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
cs.guardar(fig, OUT / "04_boxplot_colegio.png")

fig, ax = plt.subplots(figsize=(8, 5))
stats_g = []
for g in [9, 10, 11]:
    d = pres[pres["grado_escolar"] == g]["puntaje_obtenido"].dropna()
    if len(d):
        q1, med, q3 = d.quantile([.25, .5, .75])
        stats_g.append({"label": f"{g}°", "whislo": d.min(), "q1": q1,
                        "med": med, "q3": q3, "whishi": d.max()})
cs.boxplot_h(ax, stats_g, "Distribución de puntajes por grado", acortar=False)
fig.tight_layout()
cs.guardar(fig, OUT / "05_boxplot_grado.png")

fig, ax = plt.subplots(figsize=(9, 5))
cs.histograma(ax, pres["puntaje_obtenido"], "Distribución general de puntajes", linea=60)
cs.guardar(fig, OUT / "06_histograma.png")

fig, ax = plt.subplots(figsize=(9, 6))
cs.scatter_tiempo_puntaje(ax, pres)
cs.guardar(fig, OUT / "07_tiempo_vs_puntaje.png")

print("OK · figuras en:", OUT)
for p in sorted(OUT.glob("*.png")):
    print("  -", p.name)
