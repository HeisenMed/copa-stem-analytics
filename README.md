# La Copa STEM · Pipeline de datos

Pipeline de análisis de datos de **La Copa STEM** (Fundación SapienceLab). Toma los CSV
de inscripciones y resultados exportados de Supabase, los limpia con un ETL y genera
JSON listos para dashboards y figuras estadísticas. Pensado para el equipo que construye
los tableros de la Secretaría general y de los rectores/profesores por colegio.

## Quickstart

```bash
git clone <repo> && cd Copa_STEM
pip install pandas numpy matplotlib       # únicas dependencias
py etl/build_web_data.py                  # CSV -> web_data/*.json
py analysis/render_galeria.py             # JSON limpios -> analysis/figuras/*.png
```

Coloca los CSV de Supabase en `data_raw/` antes de correr el ETL (también los detecta en la raíz).

## Estructura

```
Copa_STEM/
├─ data_raw/      CSV originales de Supabase (no se editan)
├─ etl/           build_web_data.py · pipeline único: limpia, normaliza, cruza, exporta JSON
├─ web_data/      Salida JSON lista para el frontend (ver manifest.json)
├─ analysis/      Scripts de EDA (matplotlib) + figuras/ con los PNG generados
├─ theme/         copaStemTheme.js · paleta y defaults de charts
└─ examples/      Ejemplos de consumo en React/Recharts
```

## Pipeline

1. **CSV crudo** → `data_raw/`: inscripciones y resultados exportados de Supabase.
2. **ETL** (`etl/build_web_data.py`): repara mojibake, normaliza categorías, corrige edades,
   parsea arrays JSON y cruza inscripciones↔resultados por `numero_documento`.
3. **JSON** → `web_data/`: agregados sin PII para charts + detalle nominal protegido.
4. **Análisis** (`analysis/`): los scripts reusan la carga limpia del ETL (`copa_stem_data.py`)
   como única fuente de verdad y dibujan las figuras con la paleta oficial (`copa_stem_style.py`).

Para regenerar los datos basta con re-exportar los CSV y volver a correr el ETL: el
contrato JSON no cambia, así que el frontend no se toca.

## Datos de salida

`web_data/manifest.json` es el índice de entrada (lista datasets, colegios y gráfico
sugerido por serie). Datasets principales:

| Archivo | Contenido | PII |
|---|---|---|
| `meta.json` | Totales y catálogos (municipios, grados, niveles) | No |
| `kpis_global.json` | Tarjetas KPI del dashboard | No |
| `inscripciones_resumen.json` | Agregados demográficos | No |
| `resultados_resumen.json` | Puntajes globales + integridad | No |
| `colegios.json` | KPIs y distribuciones por colegio | No |
| `comparativas.json` | Rankings, cruces y boxplots | No |
| `ranking_estudiantes.json` | Top 50 + casos a revisar | Sí (auth) |
| `colegios_detalle/<slug>.json` | Tabla nominal por colegio | Sí (auth) |

Todas las series para gráficos usan el mismo contrato `{ "label", "value" }`, así cualquier
chart (barras, dona, treemap) las consume sin transformar. Las estadísticas de puntaje
vienen pre-agregadas (`{ n, promedio, mediana, min, max, aprob_60 }`).

> El gráfico recomendado por dato vive en `manifest.json → charts_sugeridos`
> (dona para composiciones, barras para ordinales, barh para rankings,
> histograma para distribuciones, stacked para cruces, scatter para tiempo vs puntaje).

## Limpieza aplicada

| Problema en los CSV | Solución |
|---|---|
| Mojibake mixto (`PÃºblica`) junto a celdas correctas (`Señora`) | Reparación ftfy-style solo sobre celdas dañadas |
| Edad corrupta (min −1, max 2025) | Fuera de `[12, 25]` → nulo → imputado con mediana por grado |
| `tipo_institucion` inconsistente (`Publica`/`Privado`) | Normalizado a `Pública`/`Privada` |
| `areas_interes`/`herramientas` como arrays JSON en texto | Parseados a listas y agregados con conteos |
| 236 resultados sin sesión/respuestas | Marcados `presento=false`, fuera de las métricas de puntaje |
| Sin clave de cruce evidente | Cruce por `numero_documento` (90.7% match) |
| Nombres de colegio con tildes/variantes | `colegio_slug` ascii-kebab estable como clave |
| PII expuesta (nombre, correo, documento) | Agregados sin PII; detalle nominal aparte con documento enmascarado |
| Columnas `_cod` redundantes y casi vacías | Ignoradas en la capa web |

## Tema visual

Paleta oficial en `theme/copaStemTheme.js` (espejada en `analysis/copa_stem_style.py`):
fondo oscuro `#0a0f16`, primario azul `#0ea5e9`, secundario morado `#8b5cf6`. Las series
múltiples alternan azul/morado para mantener consistencia entre la web y las figuras.

## Ejemplos de consumo

Hooks y componentes de ejemplo (React + Recharts) en `examples/react/`.
