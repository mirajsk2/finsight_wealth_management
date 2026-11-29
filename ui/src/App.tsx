import { useEffect, useState } from "react";
import { api } from "./api";
import type {
  HealthResponse, PortfolioAnalysis, PortfolioSeries, MarketAnalysis,
  DatasetsResponse, CsvPreview,
} from "./types";
import { Kpi, pct, num, inr } from "./components/Kpi";
import { ReturnsChart, DistributionBar } from "./components/Charts";
import { RiskForm } from "./components/RiskForm";
import { MLSection } from "./components/MLSection";
import { DataPanel, PreviewTable } from "./components/DataPanel";

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [portfolio, setPortfolio] = useState<PortfolioAnalysis | null>(null);
  const [series, setSeries] = useState<PortfolioSeries | null>(null);
  const [market, setMarket] = useState<MarketAnalysis | null>(null);
  const [datasets, setDatasets] = useState<DatasetsResponse | null>(null);
  const [preview, setPreview] = useState<CsvPreview | null>(null);
  const [error, setError] = useState("");
  const [toastMsg, setToastMsg] = useState<{ msg: string; ok: boolean } | null>(null);

  const toast = (msg: string, ok: boolean) => {
    setToastMsg({ msg, ok });
    setTimeout(() => setToastMsg(null), 5000);
  };

  useEffect(() => {
    (async () => {
      try {
        const [h, p, s, m, d] = await Promise.all([
          api.health(), api.portfolio(), api.portfolioSeries(), api.market(), api.datasets(),
        ]);
        setHealth(h); setPortfolio(p); setSeries(s); setMarket(m); setDatasets(d);
      } catch (e) {
        setError((e as Error).message);
      }
    })();
  }, []);

  const showPreview = async (bucket: string, filename: string) => {
    try {
      setPreview(await api.preview(bucket, filename));
    } catch (e) {
      toast(`Preview failed: ${(e as Error).message}`, false);
    }
  };

  const pf = portfolio?.portfolio;

  return (
    <>
      <div className="header">
        <h1>FinSight</h1>
        <span className="badge">Wealth Analytics</span>
        {health ? (
          <>
            <span className="badge">env: {health.environment}</span>
            <span className={`badge ${health.pipeline_artifacts_present ? "ok" : "warn"}`}>
              pipeline: {health.pipeline_artifacts_present ? "ok" : "no artifacts"}
            </span>
          </>
        ) : null}
        <span className="spacer" />
        {health?.report_generated_at ? (
          <span className="muted small">report {new Date(health.report_generated_at).toLocaleString()}</span>
        ) : null}
        <a className="ghost" style={{ textDecoration: "none", display: "inline-block" }} href="/docs" target="_blank" rel="noreferrer">API docs</a>
      </div>

      <main>
        {error ? (
          <div className="banner" style={{ borderLeftColor: "var(--bad)" }}>
            Could not load the dashboard: {error}. Make sure the API server is running (<code>npm run api</code>).
          </div>
        ) : null}

        <div className="banner">
          Descriptive analysis of the supplied historical data. An analytical prototype — not financial advice.
        </div>

        {portfolio ? (
          <div className="card">
            <h2>Portfolio performance — equal-weight ({portfolio.date_range[0]} → {portfolio.date_range[1]})</h2>
            <div className="grid" style={{ marginBottom: 16 }}>
              <Kpi label="Total return" value={pct(pf!.total_return)} tone={pf!.total_return >= 0 ? "pos" : "neg"} sub={`P&L ${inr(pf!.pnl_inr)}`} />
              <Kpi label="Annualized return" value={pct(pf!.annualized_return)} tone={pf!.annualized_return >= 0 ? "pos" : "neg"} />
              <Kpi label="Annualized volatility" value={pct(pf!.annualized_volatility)} />
              <Kpi label="Sharpe ratio" value={num(pf!.sharpe_ratio, 2)} tone={pf!.sharpe_ratio >= 1 ? "pos" : pf!.sharpe_ratio < 0 ? "neg" : undefined} />
              <Kpi label="Max drawdown" value={pct(pf!.max_drawdown)} tone="neg" />
              <Kpi label="Diversification ratio" value={num(pf!.diversification.diversification_ratio, 2)} sub={`avg corr ${num(pf!.diversification.avg_pairwise_correlation, 2)}`} />
            </div>
            {series ? (
              <>
                <h2 style={{ marginTop: 8 }}>Cumulative return (start = 100%)</h2>
                <ReturnsChart series={series} />
              </>
            ) : null}
          </div>
        ) : null}

        {market ? (
          <div className="card">
            <h2>Market signals ({market.rows} rows · {market.tickers} tickers · {market.date_range[0]} → {market.date_range[1]})</h2>
            <div className="grid" style={{ marginBottom: 16 }}>
              <Kpi label="RSI mean" value={num(market.rsi.mean, 1)} sub={`${market.rsi.buckets.oversold_lt30} oversold · ${market.rsi.buckets.overbought_gt70} overbought`} />
              <Kpi label="P/E range" value={`${num(market.pe_ratio.min, 1)}–${num(market.pe_ratio.max, 1)}`} sub={`mean ${num(market.pe_ratio.mean, 1)}`} />
              <Kpi label="Avg volume" value={market.volume.mean?.toLocaleString("en-IN") ?? "—"} sub={`max ${market.volume.max?.toLocaleString("en-IN")}`} />
              <Kpi label="Sector conflicts" value={String(market.sector_conflicts)} tone={market.sector_conflicts > 0 ? "neg" : "pos"} sub="unvalidated mapping" />
            </div>
            <div className="grid-2">
              <DistributionBar title="Recommended action" data={market.recommended_action} />
              <DistributionBar title="MACD signal" data={market.macd_signal} />
              <DistributionBar title="News sentiment" data={market.sentiment} />
              <div className="stat">
                <div className="k">RSI distribution</div>
                <div className="chips" style={{ marginTop: 8 }}>
                  <span className="chip">oversold &lt;30: {market.rsi.buckets.oversold_lt30}</span>
                  <span className="chip">neutral 30–70: {market.rsi.buckets.neutral_30_70}</span>
                  <span className="chip">overbought &gt;70: {market.rsi.buckets.overbought_gt70}</span>
                </div>
              </div>
            </div>
          </div>
        ) : null}

        <div className="card">
          <h2>Risk assessment &amp; asset allocation</h2>
          <RiskForm />
        </div>

        <div className="card">
          <h2>Machine learning — BUY / HOLD / SELL</h2>
          <MLSection toast={toast} />
        </div>

        {datasets ? (
          <div className="card">
            <h2>Data files</h2>
            <DataPanel data={datasets} onPreview={showPreview} />
            {preview ? (
              <div style={{ marginTop: 16 }}>
                <h2 style={{ marginBottom: 8 }}>Preview</h2>
                <PreviewTable preview={preview} />
              </div>
            ) : null}
          </div>
        ) : null}
      </main>

      {toastMsg ? (
        <div className={`toast ${toastMsg.ok ? "ok" : "err"}`}>{toastMsg.msg}</div>
      ) : null}
    </>
  );
}
