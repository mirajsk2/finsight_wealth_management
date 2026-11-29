export function Kpi({ label, value, sub, tone }: { label: string; value: string; sub?: string; tone?: "pos" | "neg" }) {
  const cls = tone === "pos" ? "pos" : tone === "neg" ? "neg" : "";
  return (
    <div className="stat">
      <div className="k">{label}</div>
      <div className={`v ${cls}`}>{value}</div>
      {sub ? <div className="s">{sub}</div> : null}
    </div>
  );
}

export function pct(v: number | null | undefined, digits = 2): string {
  if (v == null || Number.isNaN(v)) return "—";
  return `${(v * 100).toFixed(digits)}%`;
}

export function num(v: number | null | undefined, digits = 2): string {
  if (v == null || Number.isNaN(v)) return "—";
  return v.toFixed(digits);
}

export function inr(v: number | null | undefined): string {
  if (v == null || Number.isNaN(v)) return "—";
  return `₹ ${v.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}
