/**
 * Ejemplo de dashboard COPA STEM con React + Recharts.
 *   npm i recharts
 *
 * Muestra:
 *   1) Tarjetas KPI globales        (kpis_global.json)
 *   2) Inscritos por municipio      (inscripciones_resumen.json)
 *   3) Distribución de puntajes     (resultados_resumen.json)
 *   4) Ranking de colegios          (colegios.json)
 *
 * Pensado para la Secretaría general. Para el panel del rector se
 * reutilizan los mismos componentes filtrando por `colegio_slug`
 * y cargando colegios_detalle/<slug>.json (detrás de auth).
 */
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
} from "recharts";
import { useCopaData } from "./useCopaData";
import COPA, { rechartsAxis, rechartsTooltip } from "../../theme/copaStemTheme.js";

const page = {
  background: COPA.fondo, color: COPA.texto, minHeight: "100vh",
  padding: 24, fontFamily: "Inter, system-ui, sans-serif",
};
const card = {
  background: COPA.superficie, border: `1px solid ${COPA.grid}`,
  borderRadius: 14, padding: 20,
};

function KpiCard({ label, valor }) {
  return (
    <div style={card}>
      <div style={{ color: COPA.textoTenue, fontSize: 13 }}>{label}</div>
      <div style={{ color: COPA.azulClaro, fontSize: 30, fontWeight: 800 }}>
        {valor ?? "—"}
      </div>
    </div>
  );
}

/** Barra horizontal reutilizable con datos [{label, value}]. */
function BarLabelValue({ titulo, data = [], color = COPA.azul }) {
  return (
    <div style={card}>
      <h3 style={{ color: COPA.titulo, marginTop: 0 }}>{titulo}</h3>
      <ResponsiveContainer width="100%" height={Math.max(220, data.length * 34)}>
        <BarChart data={data} layout="vertical" margin={{ left: 24 }}>
          <XAxis type="number" {...rechartsAxis} />
          <YAxis type="category" dataKey="label" width={150} {...rechartsAxis} />
          <Tooltip {...rechartsTooltip} cursor={{ fill: COPA.superficie2 }} />
          <Bar dataKey="value" radius={[0, 6, 6, 0]}>
            {data.map((_, i) => (
              <Cell key={i} fill={i % 2 ? COPA.morado : color} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function DashboardCopaStem() {
  const { data: kpis } = useCopaData("kpis_global.json");
  const { data: insc } = useCopaData("inscripciones_resumen.json");
  const { data: res } = useCopaData("resultados_resumen.json");
  const { data: cole } = useCopaData("colegios.json");

  const rankingColegios = (cole?.colegios ?? [])
    .filter((c) => c.kpis.promedio_puntaje != null)
    .map((c) => ({ label: c.nombre, value: c.kpis.promedio_puntaje }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 15);

  return (
    <div style={page}>
      <h1 style={{ color: COPA.titulo }}>La Copa STEM · Panel general</h1>

      <section style={{
        display: "grid", gap: 16, marginBottom: 24,
        gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))",
      }}>
        {kpis?.tarjetas.map((t) => (
          <KpiCard key={t.id} label={t.label} valor={t.valor} />
        ))}
      </section>

      <section style={{
        display: "grid", gap: 16,
        gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
      }}>
        <BarLabelValue titulo="Inscritos por municipio" data={insc?.por_municipio} />
        <BarLabelValue titulo="Distribución de puntajes" data={res?.histograma_puntaje}
                       color={COPA.morado} />
        <BarLabelValue titulo="Top áreas de interés" data={insc?.top_areas_interes} />
        <BarLabelValue titulo="Top 15 colegios por promedio" data={rankingColegios} />
      </section>
    </div>
  );
}
