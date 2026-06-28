# -*- coding: utf-8 -*-
"""Carga de datos limpios para los análisis (reusa el pipeline ETL).
Garantiza mojibake corregido, edades válidas, listas parseadas y el cruce
inscripciones↔resultados. Un solo origen de verdad para web y EDA."""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / "etl"))
import build_web_data as _etl  # noqa: E402

FIGURAS = BASE / "analysis" / "figuras"


def cargar():
    """Devuelve (ins, res, pres). `res` ya trae municipio/tipo del estudiante."""
    ins = _etl.cargar_inscripciones()
    res = _etl.cargar_resultados()
    mapa = ins.set_index("numero_documento")[["municipio", "tipo_institucion"]]
    res = res.join(mapa, on="numero_documento")
    pres = res[res["presento"]].copy()
    return ins, res, pres


def carpeta(nombre):
    """Crea y devuelve analysis/figuras/<nombre>/."""
    d = FIGURAS / nombre
    d.mkdir(parents=True, exist_ok=True)
    return d
