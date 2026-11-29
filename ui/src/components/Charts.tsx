import type { PortfolioSeries } from "../types";
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid,
  ResponsiveContainer, PieChart, Pie, Cell, Legend,
} from "recharts";

const COLORS = ["#5b8cff", "#3ecf8f", "#f5b544", "#f06767", "#a78bfa", "#f472b6", "#38bdf8", "#fb923c", "#2dd4bf"];

export function ReturnsChart({ series }: { series: PortfolioSeries }) {
  const rows = series.dates.map((d, i) => {
    const row: Record<string, string | number> = {
      date: d,
      portfolio: series.portfolio[i],
      benchmark: series.benchmark?.[i] ?? null,
    };
    for (const [ticker, vals] of Object.entries(series.assets)) row[ticker] = vals[i];
    return row;
  });
  const tickers = Object.keys(series.assets);
  return (
    <ResponsiveContainer width="100%" height={320}>
      <LineChart data={rows} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
        <CartesianGrid stroke="#24344f" strokeDasharray="3 3" />
        <XAxis dataKey="date" tick={{ fill: "#8296b4", fontSize: 11 }} tickFormatter={(v) => v} interval="preserveStartEnd" />
        <YAxis tick={{ fill: "#8296b4", fontSize: 11 }} tickFormatter={(v) => `${(Number(v) * 100).toFixed(0)}%`} domain={["auto", "auto"]} />
        <Tooltip
          contentStyle={{ background: "#16233a", border: "1px solid #24344f", borderRadius: 8, fontSize: 12 }}
          formatter={(v: number | null) => (v == null ? "—" : `${(Number(v) * 100).toFixed(1)}%`)}
        />
        <Legend wrapperStyle={{ fontSize: 11 }} />
        <Line type="monotone" dataKey="portfolio" name="Equal-weight portfolio" stroke={COLORS[0]} strokeWidth={2.5} dot={false} />
        {series.benchmark.length > 0 && (
          <Line type="monotone" dataKey="benchmark" name={series.benchmark_name} stroke={COLORS[4]} strokeWidth={2} strokeDasharray="5 4" dot={false} />
        )}
        {tickers.map((t, i) => (
          <Line key={t} type="monotone" dataKey={t} name={t} stroke={COLORS[(i + 5) % COLORS.length]} strokeWidth={1} dot={false} />
        ))}
      </LineChart>
    </ResponsiveContainer>
  );
}

export function DistributionBar({ title, data, height = 220 }: { title: string; data: Record<string, number>; height?: number }) {
  const rows = Object.entries(data).map(([name, value]) => ({ name, value }));
  return (
    <div>
      <h2 style={{ fontSize: ".8rem" }}>{title}</h2>
      <ResponsiveContainer width="100%" height={height}>
        <BarChart data={rows} margin={{ top: 4, right: 8, bottom: 4, left: 8 }}>
          <CartesianGrid stroke="#24344f" strokeDasharray="3 3" vertical={false} />
          <XAxis dataKey="name" tick={{ fill: "#8296b4", fontSize: 11 }} />
          <YAxis tick={{ fill: "#8296b4", fontSize: 11 }} allowDecimals={false} />
          <Tooltip contentStyle={{ background: "#16233a", border: "1px solid #24344f", borderRadius: 8, fontSize: 12 }} />
          <Bar dataKey="value" radius={[4, 4, 0, 0]} isAnimationActive={false}>
            {rows.map((r, i) => (<Cell key={r.name} fill={COLORS[i % COLORS.length]} />))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function AllocationPie({ allocation }: { allocation: Record<string, number> }) {
  const rows = Object.entries(allocation)
    .filter(([k]) => !k.includes("bounds") && k !== "bounds_applied")
    .map(([name, value]) => ({ name: name.toUpperCase(), value }));
  return (
    <ResponsiveContainer width="100%" height={260}>
      <PieChart>
        <Pie data={rows} dataKey="value" nameKey="name" outerRadius={90} innerRadius={50} paddingAngle={2}>
          {rows.map((r, i) => (<Cell key={r.name} fill={COLORS[i % COLORS.length]} />))}
        </Pie>
        <Tooltip contentStyle={{ background: "#16233a", border: "1px solid #24344f", borderRadius: 8, fontSize: 12 }} formatter={(v) => `${v}%`} />
        <Legend wrapperStyle={{ fontSize: 11 }} />
      </PieChart>
    </ResponsiveContainer>
  );
}
