# -*- coding: utf-8 -*-
"""
====================================================================
 COPA STEM · ANÁLISIS GENERAL (demografía de inscritos)
--------------------------------------------------------------------
 Reescrito con la PALETA WEB (azul + morado), datos limpios del ETL y
 el MEJOR tipo de gráfico por dato. Sin mojibake ni figuras en blanco.
 Genera PNG en analysis/figuras/general/ y muestra ventanas en PyCharm.
====================================================================
"""
import pandas as pd
import matplotlib.pyplot as plt

import copa_stem_style as cs
import copa_stem_data as datos

cs.aplicar_tema()
OUT = datos.carpeta("general")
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


def stacked_de_crosstab(ax, fila, col, titulo, row_order=None):
    ct = pd.crosstab(ins[fila], ins[col])
    if row_order:
        ct = ct.reindex([r for r in row_order if r in ct.index])
    cs.stacked(ax, [str(i) for i in ct.index],
               {str(c): ct[c].tolist() for c in ct.columns}, titulo)


# ------------------------------------------------------------------
# 1) Distribución de edades (histograma)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 5))
edades = ins["edad_calculada"].dropna()
ax.hist(edades, bins=range(int(edades.min()), int(edades.max()) + 2),
        color=cs.AZUL, edgecolor=cs.TITULO)
ax.set_title("Distribución de edades", color=cs.TITULO)
ax.set_xlabel("Edad"); ax.set_ylabel("Estudiantes")
cs._estilo_ejes(ax)
cs.guardar(fig, OUT / "01_edades.png")

# ------------------------------------------------------------------
# 2) Áreas de interés y 3) Herramientas -> DONA (composición)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 9))
l, v = vc(ins.explode("areas_interes_list")["areas_interes_list"], top=8)
cs.donut(ax, l, v, "Áreas de interés (composición)")
cs.guardar(fig, OUT / "02_areas_interes.png")

fig, ax = plt.subplots(figsize=(9, 9))
l, v = vc(ins.explode("herramientas_list")["herramientas_list"], top=8)
cs.donut(ax, l, v, "Herramientas conocidas (composición)")
cs.guardar(fig, OUT / "03_herramientas.png")

# ------------------------------------------------------------------
# 4) Colegios con más inscritos (ranking, figura dedicada)
# ------------------------------------------------------------------
l, v = vc(ins["institucion_educativa"], top=13)
fig, ax = cs.figura_ranking(l, v, "Colegios con más inscritos", "Inscritos")
cs.guardar(fig, OUT / "04_colegios_inscritos.png")

# ------------------------------------------------------------------
# 5) Inscritos por municipio (dona) y 6) Tipo de institución (dona)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(8, 8))
l, v = vc(ins["municipio"])
cs.donut(ax, l, v, "Inscritos por municipio")
cs.guardar(fig, OUT / "05_municipio.png")

fig, ax = plt.subplots(figsize=(8, 8))
l, v = vc(ins["tipo_institucion"])
cs.donut(ax, l, v, "Tipo de institución")
cs.guardar(fig, OUT / "06_tipo_institucion.png")

# ------------------------------------------------------------------
# 7) Niveles de programación y robótica (barras ordinales)
# ------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(14, 5))
l, v = vc(ins["nivel_programacion"], order=ORDEN_NIVEL)
cs.barras(axs[0], l, v, "Nivel de programación", "Estudiantes")
l, v = vc(ins["nivel_robotica"], order=ORDEN_NIVEL)
cs.barras(axs[1], l, v, "Nivel de robótica", "Estudiantes")
fig.tight_layout()
cs.guardar(fig, OUT / "07_niveles.png")

# ------------------------------------------------------------------
# 8) Cruces por municipio (barras apiladas) — sin figuras en blanco
# ------------------------------------------------------------------
fig, axs = plt.subplots(1, 2, figsize=(15, 6))
stacked_de_crosstab(axs[0], "municipio", "tipo_institucion",
                    "Público vs Privado por municipio", MUNIS)
stacked_de_crosstab(axs[1], "municipio", "genero", "Género por municipio", MUNIS)
fig.tight_layout()
cs.guardar(fig, OUT / "08_municipio_cruces.png")

# ------------------------------------------------------------------
# 9) Interés en programación/robótica (escala Likert 1-5, ORDINAL)
#    El formulario pedía la razón solo cuando el interés era 1-2 (bajo).
#    -> Distribución por nivel (cuál se elige más) + interés medio por grado.
#    Rampa secuencial azul->morado para comunicar el orden de la escala.
# ------------------------------------------------------------------
# Redacción exacta del formulario de inscripción
LIKERT = {1: "1 · Nada interesado/a", 2: "2 · Poco interesado/a",
          3: "3 · Moderadamente interesado/a", 4: "4 · Bastante interesado/a",
          5: "5 · Muy interesado/a"}
interes = ins["interes_prog_robotica"].dropna().astype(int)

fig, axs = plt.subplots(1, 2, figsize=(16, 6))
fig.suptitle("Interés en programación y robótica (escala 1–5)",
             color=cs.TITULO, fontsize=15, fontweight="bold")

# (a) Distribución por nivel: ¿cuál nivel es el más seleccionado?
#     Barras HORIZONTALES -> etiquetas largas sin solaparse; rampa ordinal.
dist = interes.value_counts().reindex([1, 2, 3, 4, 5]).fillna(0)
cs.barras_h(axs[0], [LIKERT[i] for i in [1, 2, 3, 4, 5]], list(dist.values),
            "¿Qué nivel de interés se elige más?", "Estudiantes",
            colores=cs.rampa(5))

# (b) Interés promedio por grado (la escala ordinal resumida en 1 número)
prom = ins.groupby("grado_escolar")["interes_prog_robotica"].mean().reindex([9, 10, 11])
cs.barras(axs[1], [f"{g}°" for g in prom.index], [round(v, 2) for v in prom.values],
          "Interés promedio por grado", "Interés medio (1–5)",
          destacar=int(prom.values.argmax()))
axs[1].set_ylim(0, 5)
fig.tight_layout(rect=[0, 0, 1, 0.93])
cs.guardar(fig, OUT / "09_interes_likert.png")

# ------------------------------------------------------------------
# 10) Participación previa en olimpiadas por municipio (Sí/No)
# ------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(9, 6))
stacked_de_crosstab(ax, "municipio", "participacion_olimpiadas",
                    "Participación previa en olimpiadas por municipio", MUNIS)
cs.guardar(fig, OUT / "10_olimpiadas.png")

# limpiar figura 09 antigua si existe
(OUT / "09_interes_olimpiadas.png").unlink(missing_ok=True)

print("OK · figuras en:", OUT)
for p in sorted(OUT.glob("*.png")):
    print("  -", p.name)

plt.show()
