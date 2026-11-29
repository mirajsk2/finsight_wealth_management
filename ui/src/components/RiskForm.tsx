import { useState } from "react";
import { api } from "../api";
import type { RiskResult } from "../types";
import { AllocationPie } from "./Charts";

export function RiskForm() {
  const [form, setForm] = useState({
    investment_horizon_yrs: "" as string,
    capital_inr: "" as string,
    max_drawdown_pct: "" as string,
    expected_return_pct: "" as string,
    risk_appetite: "" as string,
    min_equity_pct: "" as string,
    max_equity_pct: "" as string,
  });
  const [result, setResult] = useState<RiskResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const set = (k: keyof typeof form) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>) =>
    setForm((f) => ({ ...f, [k]: e.target.value }));

  const numOrNull = (s: string) => (s.trim() === "" ? null : Number(s));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const body: Record<string, unknown> = {};
      if (numOrNull(form.investment_horizon_yrs) != null) body.investment_horizon_yrs = Number(form.investment_horizon_yrs);
      if (numOrNull(form.capital_inr) != null) body.capital_inr = Number(form.capital_inr);
      if (numOrNull(form.max_drawdown_pct) != null) body.max_drawdown_pct = Number(form.max_drawdown_pct);
      if (numOrNull(form.expected_return_pct) != null) body.expected_return_pct = Number(form.expected_return_pct);
      if (form.risk_appetite) body.risk_appetite = form.risk_appetite;
      if (numOrNull(form.min_equity_pct) != null) body.min_equity_pct = Number(form.min_equity_pct);
      if (numOrNull(form.max_equity_pct) != null) body.max_equity_pct = Number(form.max_equity_pct);
      const r = await api.riskAssess(body);
      setResult(r);
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid-2">
      <form onSubmit={submit} className="card" style={{ marginBottom: 0 }}>
        <h2>Risk assessment</h2>
        <div className="row">
          <div className="field">
            <label>Horizon (yrs)</label>
            <input value={form.investment_horizon_yrs} onChange={set("investment_horizon_yrs")} placeholder="e.g. 10" inputMode="decimal" />
          </div>
          <div className="field">
            <label>Capital (INR)</label>
            <input value={form.capital_inr} onChange={set("capital_inr")} placeholder="e.g. 1000000" inputMode="numeric" />
          </div>
          <div className="field">
            <label>Max drawdown tolerable (%)</label>
            <input value={form.max_drawdown_pct} onChange={set("max_drawdown_pct")} placeholder="e.g. 20" inputMode="decimal" />
          </div>
          <div className="field">
            <label>Target return (%)</label>
            <input value={form.expected_return_pct} onChange={set("expected_return_pct")} placeholder="e.g. 12" inputMode="decimal" />
          </div>
        </div>
        <div className="row">
          <div className="field">
            <label>Risk appetite (optional)</label>
            <select value={form.risk_appetite} onChange={set("risk_appetite")}>
              <option value="">auto (from scores)</option>
              <option>Conservative</option>
              <option>Moderate</option>
              <option>Aggressive</option>
              <option>Very Aggressive</option>
            </select>
          </div>
          <div className="field">
            <label>Min equity (%)</label>
            <input value={form.min_equity_pct} onChange={set("min_equity_pct")} placeholder="optional" inputMode="numeric" />
          </div>
          <div className="field">
            <label>Max equity (%)</label>
            <input value={form.max_equity_pct} onChange={set("max_equity_pct")} placeholder="optional" inputMode="numeric" />
          </div>
        </div>
        <div className="row">
          <button type="submit" disabled={busy}>{busy ? "Assessing…" : "Assess & allocate"}</button>
          {error ? <span className="muted small neg">{error}</span> : null}
        </div>
      </form>

      <div className="card" style={{ marginBottom: 0 }}>
        <h2>Suggested allocation</h2>
        {result ? (
          <>
            <div className="chips" style={{ marginBottom: 10 }}>
              <span className="chip">Category: {result.category}</span>
              <span className="chip">Score {result.score}</span>
              <span className="chip">Target {result.expected_return_range_pct[0]}–{result.expected_return_range_pct[1]}% p.a.</span>
            </div>
            <AllocationPie allocation={result.allocation_pct} />
            <ul className="plain small" style={{ color: "var(--muted)", lineHeight: 1.6, paddingLeft: 18 }}>
              {(result.insights ?? []).map((line, i) => (<li key={i}>{line}</li>))}
            </ul>
          </>
        ) : (
          <div className="muted">Fill in investor parameters to get a category and allocation. Heuristic only — not financial advice.</div>
        )}
      </div>
    </div>
  );
}
