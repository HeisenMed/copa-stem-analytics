/**
 * ============================================================
 *  LA COPA STEM · Tema visual obligatorio (dashboard oscuro)
 *  Paleta: azul oscuro + morado · alto contraste · fondo elegante
 * ------------------------------------------------------------
 *  Framework-agnóstico. Importable desde React, Chart.js, etc.
 *  Espejo exacto de la paleta usada en los scripts Python (EDA).
 * ============================================================
 */

export const COPA_STEM = {
  // Fondos
  fondo: "#0a0f16",        // fondo general (casi negro azulado)
  superficie: "#111827",   // tarjetas / paneles
  superficie2: "#1e293b",  // hover / filas alternas
  grid: "#334155",         // líneas de cuadrícula / bordes

  // Azules (color primario)
  azul: "#0ea5e9",
  azulClaro: "#38bdf8",
  azulOscuro: "#0369a1",

  // Morados (color secundario)
  morado: "#8b5cf6",
  moradoClaro: "#a78bfa",
  moradoOscuro: "#6d28d9",

  // Texto
  titulo: "#f8fafc",
  texto: "#e2e8f0",
  textoTenue: "#94a3b8",

  // Semánticos (úsalos con moderación)
  exito: "#22c55e",
  alerta: "#f59e0b",
  peligro: "#ef4444",
};

/** Secuencia de categorías: alterna azul/morado para series múltiples. */
export const CATEGORICAL = [
  COPA_STEM.azul,
  COPA_STEM.morado,
  COPA_STEM.azulClaro,
  COPA_STEM.moradoClaro,
  COPA_STEM.azulOscuro,
  COPA_STEM.moradoOscuro,
];

/** Gradiente azul→morado para barras/áreas destacadas. */
export const GRADIENTE = ["#0ea5e9", "#6366f1", "#8b5cf6"];

/** Defaults globales para Chart.js (Chart.defaults = { ...copaStemChartJs }). */
export const copaStemChartJs = {
  color: COPA_STEM.texto,
  borderColor: COPA_STEM.grid,
  backgroundColor: COPA_STEM.azul,
  font: { family: "Inter, system-ui, sans-serif" },
  plugins: {
    legend: { labels: { color: COPA_STEM.texto } },
    title: { color: COPA_STEM.titulo, font: { weight: "bold", size: 16 } },
  },
  scales: {
    x: { ticks: { color: COPA_STEM.textoTenue }, grid: { color: COPA_STEM.grid } },
    y: { ticks: { color: COPA_STEM.textoTenue }, grid: { color: COPA_STEM.grid } },
  },
};

/** Estilo común para los ejes/tooltip de Recharts. */
export const rechartsAxis = {
  stroke: COPA_STEM.textoTenue,
  tick: { fill: COPA_STEM.textoTenue, fontSize: 12 },
};
export const rechartsTooltip = {
  contentStyle: {
    background: COPA_STEM.superficie,
    border: `1px solid ${COPA_STEM.grid}`,
    borderRadius: 8,
    color: COPA_STEM.texto,
  },
};

export default COPA_STEM;
