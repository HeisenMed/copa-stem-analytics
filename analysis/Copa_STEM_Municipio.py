# -*- coding: utf-8 -*-
"""
====================================================================
 COPA STEM · INFORME POR MUNICIPIO
--------------------------------------------------------------------
 Para cada municipio: tablero de demografía + intereses (etiqueta corta)
 y un ranking dedicado de promedio por colegio (nombres cortos).
 Paleta web + datos limpios del ETL.
 Genera PNG en analysis/figuras/municipio/.
====================================================================
"""
import matplotlib.pyplot as plt

import copa_stem_style as cs
import copa_stem_data as datos

cs.aplicar_tema()
OUT = datos.carpeta("municipio")
ins, res, pres = datos.cargar()


def vc(s, order=None, top=None):
    c = s.dropna().value_counts()
    if order:
        c = c.reindex(order).dropna()
    if top:
        c = c.head(top)
    return list(c.index), list(c.values)


def informe(municipio):
    ins_m = ins[ins["municipio"] == municipio]
    pres_m = pres[pres["municipio"] == municipio]
    slug = cs.nombre_corto(municipio).lower().replace(" ", "-")
    if len(ins_m) < 5:
        return

    # Tablero de etiqueta corta (sin riesgo de solapamiento)
    fig, ax = plt.subplots(2, 3, figsize=(18, 11))
    fig.suptitle(f"Municipio de {municipio} · {len(ins_m)} inscritos",
                 color=cs.TITULO, fontsize=18, fontweight="bold")

    l, v = vc(ins_m["tipo_institucion"])
    cs.donut(ax[0, 0], l, v, "Tipo de institución")
    l, v = vc(ins_m["grado_escolar"], order=[9, 10, 11])
    cs.barras(ax[0, 1], [f"{g}°" for g in l], v, "Por grado", "Estudiantes")
    l, v = vc(ins_m["genero"])
    cs.donut(ax[0, 2], l, v, "Por género")
    l, v = vc(ins_m.explode("areas_interes_list")["areas_interes_list"], top=7)
    cs.donut(ax[1, 0], l, v, "Áreas de interés")
    l, v = vc(ins_m.explode("herramientas_list")["herramientas_list"], top=7)
    cs.donut(ax[1, 1], l, v, "Herramientas")
    cs.histograma(ax[1, 2], pres_m["puntaje_obtenido"],
                  "Distribución de puntajes", linea=60)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    cs.guardar(fig, OUT / f"{slug}_tablero.png")

    # Ranking dedicado de promedio por colegio
    prom = (pres_m.groupby("institucion_educativa")["puntaje_obtenido"].mean()
            .sort_values(ascending=False))
    if len(prom):
        fig, _ = cs.figura_ranking(list(prom.index), list(prom.values),
                                   f"Promedio por colegio · {municipio}",
                                   "Promedio", fmt="{:.1f}")
        cs.guardar(fig, OUT / f"{slug}_ranking.png")


for m in ["Copacabana", "Girardota"]:
    informe(m)

print("OK · figuras en:", OUT)
for p in sorted(OUT.glob("*.png")):
    print("  -", p.name)
