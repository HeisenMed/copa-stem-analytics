# -*- coding: utf-8 -*-
"""
====================================================================
 COPA STEM · PANEL POR COLEGIO × GRADO (informe del rector)
--------------------------------------------------------------------
 Para CADA colegio: histograma de puntajes en 9°, 10° y 11° con su
 promedio + comparación de promedios con tendencia. Paleta web.
 Genera un PNG por colegio en analysis/figuras/grados/.
====================================================================
"""
import numpy as np
import matplotlib.pyplot as plt

import copa_stem_style as cs
import copa_stem_data as datos

cs.aplicar_tema()
OUT = datos.carpeta("grados")
ins, res, pres = datos.cargar()


def panel(nombre, slug):
    d = pres[pres["institucion_educativa"] == nombre]
    if d.empty:
        return
    fig, axs = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(f"{nombre} · Rendimiento por grado  (N={len(d)})",
                 color=cs.TITULO, fontsize=16, fontweight="bold")
    proms, ns = {}, {}
    for (r, c), g in zip([(0, 0), (0, 1), (1, 0)], [9, 10, 11]):
        s = d[d["grado_escolar"] == g]["puntaje_obtenido"].dropna()
        proms[g], ns[g] = (s.mean() if len(s) else 0), len(s)
        axs[r, c].hist(s, bins=10, range=(0, 100), color=cs.AZUL,
                       edgecolor=cs.TITULO, linewidth=1.1)
        if len(s):
            axs[r, c].axvline(proms[g], color=cs.MORADO, lw=3, ls="--")
        axs[r, c].set_title(f"{g}° | Promedio {proms[g]:.1f} | N={ns[g]}",
                            color=cs.TITULO, fontsize=12)
        axs[r, c].set_xlabel("Puntaje"); axs[r, c].set_ylabel("Estudiantes")
        cs._estilo_ejes(axs[r, c])
    vals = [proms[g] for g in (9, 10, 11)]
    cs.barras(axs[1, 1], ["9°", "10°", "11°"], vals, "Comparación de promedios",
              "Promedio", destacar=int(np.argmax(vals)))
    axs[1, 1].plot(range(3), vals, color=cs.TITULO, lw=2, marker="o", markersize=8)
    for i, g in enumerate((9, 10, 11)):
        axs[1, 1].text(i, vals[i] + 6, f"n={ns[g]}", ha="center",
                       color=cs.TENUE, fontsize=9)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    cs.guardar(fig, OUT / f"{slug}.png")


pares = (ins[["institucion_educativa", "colegio_slug"]]
         .dropna().drop_duplicates().values.tolist())
for nombre, slug in pares:
    panel(nombre, slug)

print("OK · paneles por colegio en:", OUT)
for p in sorted(OUT.glob("*.png")):
    print("  -", p.name)
