# -*- coding: utf-8 -*-
"""
====================================================================
 LA COPA STEM  ·  PIPELINE ETL  ->  DATOS LISTOS PARA WEB
====================================================================
Lee los 2 CSV exportados de Supabase, los limpia / normaliza / cruza
y genera JSON optimizados para dashboards (KPIs, charts, tablas).

Audiencia de los dashboards:
  · Secretaría general del proyecto  -> visión global / comparativas
  · Rectores y profesores por colegio -> drill-down de su institución

Uso:
    py etl/build_web_data.py

Salida:  ./web_data/*.json   (ver manifest.json)
Sin dependencias fuera de pandas/numpy (ya presentes en el proyecto).
====================================================================
"""

from __future__ import annotations
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

# --------------------------------------------------------------------
# RUTAS
# --------------------------------------------------------------------
BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data_raw"
OUT = BASE / "web_data"

# Acepta los CSV tanto en data_raw/ (recomendado) como en la raíz (actual).
def _find(name_part: str) -> Path:
    for folder in (RAW, BASE):
        hits = list(folder.glob(f"*{name_part}*.csv"))
        if hits:
            return hits[0]
    raise FileNotFoundError(f"No se encontró ningún CSV con '{name_part}'")

CSV_INSCRIPCIONES = _find("inscripciones")
CSV_RESULTADOS = _find("Resultados")

# --------------------------------------------------------------------
# 1. UTILIDADES DE LIMPIEZA
# --------------------------------------------------------------------
def fix_mojibake(s):
    """Repara texto doble-codificado (PÃºblica -> Pública) SIN romper
    las celdas que ya están bien (Señora). Estilo ftfy minimalista."""
    if not isinstance(s, str):
        return s
    try:
        repaired = s.encode("latin-1").decode("utf-8")
        # solo aceptamos si efectivamente eliminó secuencias sospechosas
        if "Ã" in s or "Â" in s or "â€" in s:
            return repaired
        return s
    except (UnicodeEncodeError, UnicodeDecodeError):
        return s


def clean_text(s):
    if not isinstance(s, str):
        return s
    s = fix_mojibake(s).replace("\n", " ").replace("\r", " ")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def slugify(s: str) -> str:
    s = fix_mojibake(str(s))
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s or "sin-nombre"


def title_es(s):
    s = clean_text(s)
    return s.title() if isinstance(s, str) else s


def to_records(df: pd.DataFrame):
    """DataFrame -> lista de dicts con NaN convertidos a None (JSON válido)."""
    return json.loads(df.to_json(orient="records", force_ascii=False))


def write_json(name: str, payload, subdir: str | None = None):
    folder = OUT / subdir if subdir else OUT
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / name
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    return path.relative_to(OUT).as_posix()


def vc(series: pd.Series, order=None) -> list[dict]:
    """value_counts -> [{label, value}] listo para chart de barras/pie."""
    counts = series.dropna().value_counts()
    if order:
        counts = counts.reindex(order).dropna()
    return [{"label": str(k), "value": int(v)} for k, v in counts.items()]


def parse_json_array(value):
    """'[\"A\",\"B\"]' -> ['A','B'] de forma segura."""
    if pd.isna(value):
        return []
    if isinstance(value, list):
        return value
    txt = fix_mojibake(str(value))
    try:
        parsed = json.loads(txt)
        return parsed if isinstance(parsed, list) else [parsed]
    except json.JSONDecodeError:
        return [txt] if txt and txt.lower() != "null" else []


# Órdenes canónicos para variables ordinales (mejor lectura en charts)
ORDEN_NIVEL = ["Ninguna", "Básica", "Intermedia", "Avanzada"]
ORDEN_GRADO = [9, 10, 11]

# --------------------------------------------------------------------
# 2. CARGA + LIMPIEZA DE INSCRIPCIONES
# --------------------------------------------------------------------
def cargar_inscripciones() -> pd.DataFrame:
    df = pd.read_csv(CSV_INSCRIPCIONES, encoding="utf-8", dtype={"numero_documento": str})
    df.columns = df.columns.str.strip().str.lower()

    # Texto: reparar mojibake + normalizar
    text_cols = [
        "nombres", "apellidos", "municipio", "institucion_educativa",
        "tipo_institucion", "genero", "jornada", "nivel_programacion",
        "nivel_robotica", "participacion_olimpiadas", "con_quien_vive",
        "computador_en_casa", "internet_en_casa", "tipo_documento",
    ]
    for c in text_cols:
        if c in df.columns:
            df[c] = df[c].map(clean_text)

    # Normalizaciones puntuales
    df["tipo_institucion"] = df["tipo_institucion"].replace(
        {"Publica": "Pública", "Privado": "Privada"}
    )
    df["nombres"] = df["nombres"].map(title_es)
    df["apellidos"] = df["apellidos"].map(title_es)
    df["nombre_completo"] = (df["nombres"].fillna("") + " " + df["apellidos"].fillna("")).str.strip()

    # Edad: corregir valores imposibles (-1, años de nacimiento, etc.)
    df["edad_calculada"] = pd.to_numeric(df["edad_calculada"], errors="coerce")
    df.loc[(df["edad_calculada"] < 12) | (df["edad_calculada"] > 25), "edad_calculada"] = np.nan
    mediana_grado = df.groupby("grado_escolar")["edad_calculada"].transform("median")
    df["edad_calculada"] = df["edad_calculada"].fillna(mediana_grado).round().astype("Int64")

    # Outlier de municipio: "Bello" con 1 registro -> se conserva pero se marca
    df["municipio"] = df["municipio"].replace({"": np.nan})

    # Listas (areas / herramientas) -> listas reales
    df["areas_interes_list"] = df["areas_interes"].map(parse_json_array)
    df["herramientas_list"] = df["herramientas_conocidas"].map(parse_json_array)

    # Documento normalizado para el cruce
    df["numero_documento"] = df["numero_documento"].astype(str).str.strip()

    # Slug de colegio (clave estable para el frontend)
    df["colegio_slug"] = df["institucion_educativa"].map(slugify)
    return df


# --------------------------------------------------------------------
# 3. CARGA + LIMPIEZA DE RESULTADOS
# --------------------------------------------------------------------
def cargar_resultados() -> pd.DataFrame:
    df = pd.read_csv(CSV_RESULTADOS, encoding="utf-8", dtype={"numero_documento": str})
    df.columns = df.columns.str.strip().str.lower()

    for c in ["nombres", "apellidos", "institucion_educativa"]:
        df[c] = df[c].map(clean_text)
    df["nombres"] = df["nombres"].map(title_es)
    df["apellidos"] = df["apellidos"].map(title_es)
    df["nombre_completo"] = (df["nombres"].fillna("") + " " + df["apellidos"].fillna("")).str.strip()

    df["numero_documento"] = df["numero_documento"].astype(str).str.strip()
    df["colegio_slug"] = df["institucion_educativa"].map(slugify)

    # Numéricos
    df["puntaje_obtenido"] = pd.to_numeric(df["puntaje_obtenido"], errors="coerce")
    df["tiempo_usado_segundos"] = pd.to_numeric(df["tiempo_usado_segundos"], errors="coerce")
    df["tiempo_minutos"] = (df["tiempo_usado_segundos"] / 60).round(1)
    df["grado_escolar"] = pd.to_numeric(df["grado_escolar"], errors="coerce").astype("Int64")

    # ¿Presentó la prueba?  (respuestas nulas = no presentó / sesión vacía)
    df["presento"] = df["respuestas"].notna()

    # Anti-fraude consolidado
    af = ["cambios_pestana", "intentos_copiar", "intentos_pegar", "intentos_click_derecho"]
    df["alertas_total"] = df[af].fillna(0).sum(axis=1).astype(int)
    # N° de eventos sospechosos registrados (longitud del array JSON)
    df["eventos_count"] = df["eventos_sospechosos"].map(lambda x: len(parse_json_array(x)))
    # Índice de riesgo ponderado (copiar/pegar/click pesan más que cambiar de pestaña)
    df["indice_riesgo"] = (
        df["cambios_pestana"].fillna(0)
        + df["intentos_copiar"].fillna(0) * 2
        + df["intentos_pegar"].fillna(0) * 2
        + df["intentos_click_derecho"].fillna(0) * 2
        + df["eventos_count"]
    ).astype(int)
    # Sobresaliente y criterio de revisión (puntaje alto en tiempo muy corto)
    df["sobresaliente"] = df["presento"] & (df["puntaje_obtenido"] >= 80)
    df["revisar"] = (df["presento"]) & (df["tiempo_minutos"] < 10) & (df["puntaje_obtenido"] >= 80)

    return df


# --------------------------------------------------------------------
# 4. AGREGACIONES PARA WEB
# --------------------------------------------------------------------
# Redacción EXACTA del formulario de inscripción (escala de interés)
LIKERT_INTERES = {
    1: "Nada interesado/a",
    2: "Poco interesado/a",
    3: "Moderadamente interesado/a",
    4: "Bastante interesado/a",
    5: "Muy interesado/a",
}


def _interes_likert(ins: pd.DataFrame) -> list[dict]:
    """Distribución del interés 1-5 con etiqueta Likert y `nivel` ordinal."""
    s = pd.to_numeric(ins["interes_prog_robotica"], errors="coerce").dropna().astype(int)
    counts = s.value_counts().reindex([1, 2, 3, 4, 5]).fillna(0)
    return [{"nivel": int(k), "label": f"{k} · {LIKERT_INTERES[k]}", "value": int(v)}
            for k, v in counts.items()]


def _interes_por_grado(ins: pd.DataFrame) -> list[dict]:
    """Interés medio (1-5) por grado: resume la escala ordinal en un número."""
    s = pd.to_numeric(ins["interes_prog_robotica"], errors="coerce")
    prom = s.groupby(ins["grado_escolar"]).mean().reindex(ORDEN_GRADO)
    return [{"grado": int(g), "promedio": round(float(v), 2)}
            for g, v in prom.items() if pd.notna(v)]


def bloque_resumen_inscripciones(ins: pd.DataFrame) -> dict:
    areas = ins.explode("areas_interes_list")["areas_interes_list"]
    herr = ins.explode("herramientas_list")["herramientas_list"]
    return {
        "por_municipio": vc(ins["municipio"]),
        "por_tipo_institucion": vc(ins["tipo_institucion"]),
        "por_grado": vc(ins["grado_escolar"], order=ORDEN_GRADO),
        "por_genero": vc(ins["genero"]),
        "por_estrato": vc(ins["estrato"], order=[1, 2, 3, 4, 5, 6]),
        "por_jornada": vc(ins["jornada"]),
        "nivel_programacion": vc(ins["nivel_programacion"], order=ORDEN_NIVEL),
        "nivel_robotica": vc(ins["nivel_robotica"], order=ORDEN_NIVEL),
        "participacion_olimpiadas": vc(ins["participacion_olimpiadas"]),
        "recursos_casa": {
            "computador": vc(ins["computador_en_casa"]),
            "internet": vc(ins["internet_en_casa"]),
        },
        "top_areas_interes": vc(areas)[:10],
        "top_herramientas": vc(herr)[:10],
        # Interés en prog/robótica: escala Likert ORDINAL 1-5 (no categórica).
        # El formulario pedía la razón solo cuando el interés era 1-2 (bajo).
        "interes_prog_robotica": _interes_likert(ins),
        "interes_promedio_por_grado": _interes_por_grado(ins),
    }


def _stats_puntaje(s: pd.Series) -> dict:
    s = s.dropna()
    if s.empty:
        return {"n": 0, "promedio": None, "mediana": None, "min": None, "max": None}
    return {
        "n": int(s.size),
        "promedio": round(float(s.mean()), 1),
        "mediana": round(float(s.median()), 1),
        "min": round(float(s.min()), 1),
        "max": round(float(s.max()), 1),
        "aprob_60": round(float((s >= 60).mean() * 100), 1),
    }


def _histograma(s: pd.Series, bins=(0, 20, 40, 60, 80, 100)) -> list[dict]:
    s = s.dropna()
    cats = pd.cut(s, bins=list(bins), include_lowest=True)
    labels = [f"{int(bins[i])}-{int(bins[i+1])}" for i in range(len(bins) - 1)]
    counts = cats.value_counts(sort=False)
    return [{"label": lbl, "value": int(v)} for lbl, v in zip(labels, counts)]


def _boxstats(s: pd.Series) -> dict | None:
    """Resumen de 5 números para boxplots (web)."""
    s = s.dropna()
    if s.empty:
        return None
    return {
        "min": round(float(s.min()), 1),
        "q1": round(float(s.quantile(0.25)), 1),
        "mediana": round(float(s.median()), 1),
        "q3": round(float(s.quantile(0.75)), 1),
        "max": round(float(s.max()), 1),
        "n": int(s.size),
    }


def bloque_resumen_resultados(res: pd.DataFrame) -> dict:
    pres = res[res["presento"]]
    by_grado = []
    for g in ORDEN_GRADO:
        sub = pres[pres["grado_escolar"] == g]["puntaje_obtenido"]
        st = _stats_puntaje(sub)
        st["grado"] = g
        by_grado.append(st)
    # Boxplot de puntaje por grado (5 números)
    boxplot_por_grado = [
        {"grado": g, **(_boxstats(pres[pres["grado_escolar"] == g]["puntaje_obtenido"]) or {})}
        for g in ORDEN_GRADO
    ]
    # Dispersión tiempo vs puntaje (para detectar el cuadrante sospechoso)
    disp = pres[["tiempo_minutos", "puntaje_obtenido", "revisar"]].dropna()
    tiempo_vs_puntaje = [
        {"tiempo": round(float(t), 1), "puntaje": int(p), "revisar": bool(r)}
        for t, p, r in zip(disp["tiempo_minutos"], disp["puntaje_obtenido"], disp["revisar"])
    ]
    return {
        "global": _stats_puntaje(pres["puntaje_obtenido"]),
        "histograma_puntaje": _histograma(pres["puntaje_obtenido"]),
        "por_grado": by_grado,
        "boxplot_por_grado": boxplot_por_grado,
        "tiempo_vs_puntaje": tiempo_vs_puntaje,
        "tiempo_minutos": {
            "promedio": round(float(pres["tiempo_minutos"].mean()), 1),
            "mediana": round(float(pres["tiempo_minutos"].median()), 1),
        },
        "integridad": {
            "casos_a_revisar": int(res["revisar"].sum()),
            "con_alertas": int((res["alertas_total"] > 0).sum()),
            "sobresalientes": int(res["sobresaliente"].sum()),
            "cambios_pestana": int(res["cambios_pestana"].sum()),
            "click_derecho": int(res["intentos_click_derecho"].sum()),
        },
    }


def bloque_colegios(ins: pd.DataFrame, res: pd.DataFrame) -> list[dict]:
    """Un objeto por colegio: KPIs + distribuciones (sin PII). Drill-down."""
    pres = res[res["presento"]]
    colegios = []
    catalogo = (
        ins[["colegio_slug", "institucion_educativa", "municipio", "tipo_institucion"]]
        .dropna(subset=["colegio_slug"])
        .drop_duplicates("colegio_slug")
        .set_index("colegio_slug")
    )
    slugs = sorted(set(ins["colegio_slug"]) | set(res["colegio_slug"]))
    for slug in slugs:
        if slug == "sin-nombre":
            continue
        ins_c = ins[ins["colegio_slug"] == slug]
        res_c = res[res["colegio_slug"] == slug]
        pres_c = res_c[res_c["presento"]]
        meta = catalogo.loc[slug] if slug in catalogo.index else None
        nombre = (
            meta["institucion_educativa"] if meta is not None
            else res_c["institucion_educativa"].dropna().iloc[0] if not res_c.empty
            else slug
        )
        n_insc = int(len(ins_c))
        n_pres = int(len(pres_c))
        colegios.append({
            "slug": slug,
            "nombre": nombre,
            "municipio": (meta["municipio"] if meta is not None else None),
            "tipo_institucion": (meta["tipo_institucion"] if meta is not None else None),
            "kpis": {
                "inscritos": n_insc,
                "presentaron": n_pres,
                "tasa_presentacion": round(n_pres / n_insc * 100, 1) if n_insc else None,
                "promedio_puntaje": _stats_puntaje(pres_c["puntaje_obtenido"])["promedio"],
                "aprobacion_60": _stats_puntaje(pres_c["puntaje_obtenido"]).get("aprob_60"),
                "pct_sobresalientes": round(float(pres_c["sobresaliente"].mean() * 100), 1) if n_pres else None,
                "indice_riesgo_prom": round(float(res_c["indice_riesgo"].mean()), 2) if not res_c.empty else None,
                "casos_a_revisar": int(res_c["revisar"].sum()),
            },
            "distribuciones": {
                "por_grado": vc(ins_c["grado_escolar"], order=ORDEN_GRADO),
                "por_genero": vc(ins_c["genero"]),
                "nivel_programacion": vc(ins_c["nivel_programacion"], order=ORDEN_NIVEL),
                "histograma_puntaje": _histograma(pres_c["puntaje_obtenido"]),
                "boxplot_puntaje": _boxstats(pres_c["puntaje_obtenido"]),
                # Panel por grado (alimenta el cuadro 2x2 del rector)
                "puntaje_por_grado": [
                    {**_stats_puntaje(pres_c[pres_c["grado_escolar"] == g]["puntaje_obtenido"]), "grado": g}
                    for g in ORDEN_GRADO
                ],
                "histograma_por_grado": [
                    {"grado": g, "histograma": _histograma(pres_c[pres_c["grado_escolar"] == g]["puntaje_obtenido"])}
                    for g in ORDEN_GRADO
                ],
            },
        })
    # ordenar por inscritos desc
    colegios.sort(key=lambda c: c["kpis"]["inscritos"], reverse=True)
    return colegios


def _crosstab_stacked(df: pd.DataFrame, row: str, col: str, row_order=None) -> dict:
    """Tabla cruzada -> formato directo para barras apiladas en Recharts:
    {categorias:[...], datos:[{grupo, <cat>:n, ...}]}"""
    ct = pd.crosstab(df[row], df[col])
    if row_order:
        ct = ct.reindex([r for r in row_order if r in ct.index])
    cats = [str(c) for c in ct.columns]
    datos = []
    for grupo, fila in ct.iterrows():
        registro = {"grupo": str(grupo)}
        registro.update({str(k): int(v) for k, v in fila.items()})
        datos.append(registro)
    return {"categorias": cats, "datos": datos}


def bloque_comparativas(ins: pd.DataFrame, res: pd.DataFrame) -> dict:
    """Gráficos comparativos clave para la Secretaría general."""
    pres = res[res["presento"]]
    munis = ins["municipio"].dropna().value_counts().index.tolist()

    # Ranking de promedio por colegio (barh)
    prom_c = (pres.groupby("institucion_educativa")["puntaje_obtenido"].mean()
              .sort_values(ascending=False))
    ranking_promedio = [{"label": k, "value": round(float(v), 1)} for k, v in prom_c.items()]

    # Integridad por colegio: estudiantes con alertas y casos a revisar
    integridad = (res.assign(con_alerta=res["alertas_total"] > 0)
                  .groupby("institucion_educativa")
                  .agg(con_alertas=("con_alerta", "sum"),
                       casos_a_revisar=("revisar", "sum"))
                  .reset_index()
                  .sort_values("con_alertas", ascending=False))
    integridad_colegios = [
        {"label": r["institucion_educativa"],
         "con_alertas": int(r["con_alertas"]),
         "casos_a_revisar": int(r["casos_a_revisar"])}
        for _, r in integridad.iterrows() if r["con_alertas"] or r["casos_a_revisar"]
    ]

    # Comparativa por municipio (KPIs lado a lado) -> útil como "mapa" tabular
    pres_muni = pres.join(ins.set_index("numero_documento")["municipio"],
                          on="numero_documento", rsuffix="_ins")
    por_municipio = []
    for m in munis:
        ins_m = ins[ins["municipio"] == m]
        pres_m = pres_muni[pres_muni["municipio"] == m]
        por_municipio.append({
            "municipio": m,
            "inscritos": int(len(ins_m)),
            "presentaron": int(len(pres_m)),
            "promedio": _stats_puntaje(pres_m["puntaje_obtenido"])["promedio"],
            "colegios": int(ins_m["colegio_slug"].nunique()),
        })

    # % sobresalientes (>=80) por colegio
    sob = (pres.groupby("institucion_educativa")["sobresaliente"].mean().mul(100)
           .sort_values(ascending=False))
    sobresalientes_colegio = [{"label": k, "value": round(float(v), 1)} for k, v in sob.items()]

    # Índice de riesgo promedio por colegio
    rg = (res.groupby("institucion_educativa")["indice_riesgo"].mean()
          .sort_values(ascending=False))
    riesgo_colegio = [{"label": k, "value": round(float(v), 2)} for k, v in rg.items()]

    # Boxplot de puntaje por colegio (ordenado por mediana)
    box_colegio = []
    for nombre, sub in pres.groupby("institucion_educativa"):
        bs = _boxstats(sub["puntaje_obtenido"])
        if bs:
            box_colegio.append({"label": nombre, **bs})
    box_colegio.sort(key=lambda d: d["mediana"], reverse=True)

    return {
        "publico_privado_por_municipio": _crosstab_stacked(ins, "municipio", "tipo_institucion", munis),
        "genero_por_municipio": _crosstab_stacked(ins, "municipio", "genero", munis),
        "nivel_programacion_por_grado": _crosstab_stacked(ins, "grado_escolar", "nivel_programacion", ORDEN_GRADO),
        "ranking_promedio_colegio": ranking_promedio,
        "sobresalientes_por_colegio": sobresalientes_colegio,
        "riesgo_por_colegio": riesgo_colegio,
        "boxplot_por_colegio": box_colegio,
        "integridad_colegios": integridad_colegios,
        "por_municipio": por_municipio,
    }


def bloque_detalle_colegio(slug: str, ins: pd.DataFrame, res: pd.DataFrame) -> dict:
    """Tabla nominal por colegio (PII) para el rector/profesor de ESE colegio.
    El documento se enmascara; servir SIEMPRE detrás de autenticación."""
    res_c = res[res["colegio_slug"] == slug].copy()

    def mask_doc(d):
        d = str(d)
        return ("****" + d[-4:]) if len(d) >= 4 else "****"

    res_c["documento"] = res_c["numero_documento"].map(mask_doc)
    cols = [
        "nombre_completo", "documento", "grado_escolar", "presento",
        "puntaje_obtenido", "tiempo_minutos", "alertas_total", "revisar",
    ]
    tabla = res_c[cols].sort_values("puntaje_obtenido", ascending=False, na_position="last")
    nombre = res_c["institucion_educativa"].dropna().iloc[0] if not res_c.empty else slug
    return {
        "slug": slug,
        "nombre": nombre,
        "generado_en": datetime.now(timezone.utc).isoformat(),
        "estudiantes": to_records(tabla),
    }


# --------------------------------------------------------------------
# 5. MAIN
# --------------------------------------------------------------------
def main():
    print("Cargando y limpiando datos...")
    ins = cargar_inscripciones()
    res = cargar_resultados()

    OUT.mkdir(parents=True, exist_ok=True)
    generado = datetime.now(timezone.utc).isoformat()

    # --- META ---
    meta = {
        "proyecto": "La Copa STEM",
        "generado_en": generado,
        "fuente": "Supabase (export CSV)",
        "totales": {
            "inscritos": int(len(ins)),
            "resultados_registrados": int(len(res)),
            "presentaron_prueba": int(res["presento"].sum()),
            "colegios": int(ins["colegio_slug"].nunique()),
            "municipios": int(ins["municipio"].nunique()),
        },
        "catalogos": {
            "municipios": sorted(ins["municipio"].dropna().unique().tolist()),
            "grados": ORDEN_GRADO,
            "niveles": ORDEN_NIVEL,
        },
    }

    # --- KPIs GLOBALES (tarjetas del dashboard) ---
    pres = res[res["presento"]]
    kpis = {
        "generado_en": generado,
        "tarjetas": [
            {"id": "inscritos", "label": "Estudiantes inscritos", "valor": int(len(ins))},
            {"id": "colegios", "label": "Colegios participantes", "valor": int(ins["colegio_slug"].nunique())},
            {"id": "municipios", "label": "Municipios", "valor": int(ins["municipio"].nunique())},
            {"id": "presentaron", "label": "Presentaron la prueba", "valor": int(len(pres))},
            {"id": "tasa_presentacion", "label": "Tasa de presentación (%)",
             "valor": round(len(pres) / len(ins) * 100, 1) if len(ins) else None},
            {"id": "promedio", "label": "Promedio general", "valor": _stats_puntaje(pres["puntaje_obtenido"])["promedio"]},
            {"id": "aprobacion", "label": "Aprobación ≥60 (%)", "valor": _stats_puntaje(pres["puntaje_obtenido"]).get("aprob_60")},
            {"id": "revisar", "label": "Casos a revisar", "valor": int(res["revisar"].sum())},
        ],
    }

    files = {}
    files["meta.json"] = write_json("meta.json", meta)
    files["kpis_global.json"] = write_json("kpis_global.json", kpis)
    files["inscripciones_resumen.json"] = write_json(
        "inscripciones_resumen.json",
        {"generado_en": generado, **bloque_resumen_inscripciones(ins)},
    )
    files["resultados_resumen.json"] = write_json(
        "resultados_resumen.json",
        {"generado_en": generado, **bloque_resumen_resultados(res)},
    )

    colegios = bloque_colegios(ins, res)
    files["colegios.json"] = write_json(
        "colegios.json", {"generado_en": generado, "colegios": colegios}
    )
    files["comparativas.json"] = write_json(
        "comparativas.json", {"generado_en": generado, **bloque_comparativas(ins, res)}
    )

    # Ranking de estudiantes (PII -> detrás de auth): top + sospechosos
    def _mask(d):
        d = str(d); return ("****" + d[-4:]) if len(d) >= 4 else "****"
    pres_r = res[res["presento"]].copy()
    pres_r["documento"] = pres_r["numero_documento"].map(_mask)
    cols_top = ["nombre_completo", "documento", "institucion_educativa",
                "grado_escolar", "puntaje_obtenido", "tiempo_minutos"]
    top = pres_r.sort_values("puntaje_obtenido", ascending=False).head(50)[cols_top]
    sosp = pres_r[pres_r["revisar"]][cols_top + ["indice_riesgo"]] \
        .sort_values("indice_riesgo", ascending=False)
    files["ranking_estudiantes.json"] = write_json("ranking_estudiantes.json", {
        "generado_en": generado,
        "nota_pii": "Contiene datos personales; servir solo tras autenticación.",
        "top_estudiantes": to_records(top),
        "estudiantes_a_revisar": to_records(sosp),
    })

    # Detalle nominal por colegio (PII, detrás de auth)
    detalle_index = []
    for c in colegios:
        slug = c["slug"]
        rel = write_json(f"{slug}.json", bloque_detalle_colegio(slug, ins, res), subdir="colegios_detalle")
        detalle_index.append({"slug": slug, "nombre": c["nombre"], "archivo": rel})

    # --- MANIFEST (índice para el frontend) ---
    manifest = {
        "proyecto": "La Copa STEM",
        "generado_en": generado,
        "version": "1.0",
        "datasets": {
            "meta": "meta.json",
            "kpis_global": "kpis_global.json",
            "inscripciones_resumen": "inscripciones_resumen.json",
            "resultados_resumen": "resultados_resumen.json",
            "colegios": "colegios.json",
            "comparativas": "comparativas.json",
            "ranking_estudiantes": "ranking_estudiantes.json",
        },
        # Tipo de gráfico recomendado por serie (mejor forma de evidenciar el dato)
        "charts_sugeridos": {
            "por_municipio": "donut",
            "por_tipo_institucion": "donut",
            "por_genero": "donut",
            "top_areas_interes": "donut",
            "top_herramientas": "donut",
            "por_grado": "bar",
            "por_estrato": "bar",
            "nivel_programacion": "bar",
            "nivel_robotica": "bar",
            "interes_prog_robotica": "bar_ordinal",
            "interes_promedio_por_grado": "bar",
            "histograma_puntaje": "histogram",
            "histograma_por_grado": "histogram",
            "por_grado_puntaje": "bar",
            "boxplot_por_grado": "boxplot",
            "boxplot_por_colegio": "boxplot",
            "tiempo_vs_puntaje": "scatter",
            "ranking_promedio_colegio": "bar_horizontal",
            "sobresalientes_por_colegio": "bar_horizontal",
            "riesgo_por_colegio": "bar_horizontal",
            "integridad_colegios": "bar_horizontal",
            "publico_privado_por_municipio": "stacked_bar",
            "genero_por_municipio": "stacked_bar",
            "nivel_programacion_por_grado": "stacked_bar",
        },
        "colegios_detalle": detalle_index,
        "nota_pii": "Los archivos en colegios_detalle/ contienen datos personales; "
                    "servir únicamente detrás de autenticación por colegio.",
    }
    write_json("manifest.json", manifest)

    print(f"\nOK. {len(colegios)} colegios procesados.")
    print(f"JSON generados en: {OUT}")
    for k, v in files.items():
        print(f"  - {v}")
    print(f"  - colegios_detalle/  ({len(detalle_index)} archivos)")
    print(f"  - manifest.json")


if __name__ == "__main__":
    main()
