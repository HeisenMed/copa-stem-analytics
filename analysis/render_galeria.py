# -*- coding: utf-8 -*-
"""
Galería COPA STEM (boards A-C): demografía, intereses y comparativas con la
PALETA WEB y el MEJOR tipo de gráfico. Solo gráficos de ETIQUETA CORTA en las
rejillas; los rankings por colegio (nombres largos) viven en figuras dedicadas
generadas por los scripts Copa_STEM_*.py (sin solapamiento).

    py analysis/render_galeria.py   ->  analysis/figuras/*.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

import copa_stem_style as cs
import copa_stem_data as datos

cs.aplicar_tema()
FIG = datos.FIGURAS
FIG.mkdir(parents=True, exist_ok=True)
ins, res, pres = datos.cargar()

ORDEN_NIVEL = ["Ninguna", "Básica", "Intermedia", "Avanzada"]
MUNIS = ["Copacabana", "Girardota", "Bello"]


def vc(s, order=None, top=None):
    c = s.dropna().value_counts()
    if order:
        c = c.reindex(order).dropna()
    if top:
        c = c.head(top)
    return list(c.index), list(c.values)


def stacked_ct(ax, fila, col, titulo, row_order=None, fmt_col=str):
    ct = pd.crosstab(ins[fila], ins[col])
    if row_order:
        ct = ct.reindex([r for r in row_order if r in ct.index])
    cs.stacked(ax, [str(i) for i in ct.index],
               {fmt_col(c): ct[c].tolist() for c in ct.columns}, titulo)


# ============================================================ A · DEMOGRAFÍA
figA, ax = plt.subplots(2, 3, figsize=(18, 10))
figA.suptitle("La Copa STEM · Demografía de inscritos", color=cs.TITULO,
              fontsize=18, fontweight="bold")
l, v = vc(ins["municipio"]); cs.donut(ax[0, 0], l, v, "Inscritos por municipio")
l, v = vc(ins["tipo_institucion"]); cs.donut(ax[0, 1], l, v, "Tipo de institución")
l, v = vc(ins["grado_escolar"], order=[9, 10, 11])
cs.barras(ax[0, 2], [f"{g}°" for g in l], v, "Por grado escolar", "Estudiantes")
l, v = vc(ins["genero"]); cs.donut(ax[1, 0], l, v, "Por género")
l, v = vc(ins["nivel_programacion"], order=ORDEN_NIVEL)
cs.barras(ax[1, 1], l, v, "Nivel de programación", "Estudiantes")
l, v = vc(ins["estrato"], order=[1, 2, 3, 4, 5, 6])
cs.barras(ax[1, 2], l, v, "Estrato socioeconómico", "Estudiantes")
figA.tight_layout(rect=[0, 0, 1, 0.96])
cs.guardar(figA, FIG / "A_demografia.png")

# ============================================================ B · INTERESES
figB, ax = plt.subplots(1, 3, figsize=(20, 7))
figB.suptitle("La Copa STEM · Intereses y herramientas", color=cs.TITULO,
              fontsize=18, fontweight="bold")
l, v = vc(ins.explode("areas_interes_list")["areas_interes_list"], top=8)
cs.donut(ax[0], l, v, "Áreas de interés (composición)")
l, v = vc(ins.explode("herramientas_list")["herramientas_list"], top=8)
cs.donut(ax[1], l, v, "Herramientas conocidas (composición)")
l, v = vc(ins["nivel_robotica"], order=ORDEN_NIVEL)
cs.barras(ax[2], l, v, "Nivel de robótica", "Estudiantes")
figB.tight_layout(rect=[0, 0, 1, 0.94])
cs.guardar(figB, FIG / "B_intereses.png")

# ====================================== C · COMPARATIVAS (etiqueta corta)
figC, ax = plt.subplots(2, 3, figsize=(20, 11))
figC.suptitle("La Copa STEM · Resultados y comparativas", color=cs.TITULO,
              fontsize=18, fontweight="bold")
cs.histograma(ax[0, 0], pres["puntaje_obtenido"], "Distribución de puntajes", linea=60)
prom_g = pres.groupby("grado_escolar")["puntaje_obtenido"].mean().reindex([9, 10, 11]).dropna()
cs.barras(ax[0, 1], [f"{int(g)}°" for g in prom_g.index], list(prom_g.values),
          "Promedio por grado", "Promedio", destacar=int(prom_g.values.argmax()))
cs.scatter_tiempo_puntaje(ax[0, 2], pres)
stacked_ct(ax[1, 0], "municipio", "tipo_institucion",
           "Público vs Privado por municipio", MUNIS)
stacked_ct(ax[1, 1], "municipio", "genero", "Género por municipio", MUNIS)
stacked_ct(ax[1, 2], "grado_escolar", "nivel_programacion",
           "Nivel de programación por grado", [9, 10, 11])
figC.tight_layout(rect=[0, 0, 1, 0.96])
cs.guardar(figC, FIG / "C_resultados.png")

print("OK · galería A-C en:", FIG)
for p in sorted(FIG.glob("[A-C]_*.png")):
    print("  -", p.name)
