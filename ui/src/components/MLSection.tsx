import { useState } from "react";
import { api } from "../api";
import type { ModelStatus, ModelTrainResult, Prediction } from "../types";
import { Kpi, num } from "./Kpi";

export function MLSection({ toast }: { toast: (msg: string, ok: boolean) => void }) {
  const [status, setStatus] = useState<ModelStatus | null>(null);
  const [training, setTraining] = useState(false);
  const [prediction, setPrediction] = useState<Prediction | null>(null);

  const [rsi, setRsi] = useState("55");
  const [pe, setPe] = useState("20");
  const [volume, setVolume] = useState("5000000");
  const [move, setMove] = useState("0.02");
  const [macd, setMacd] = useState("Hold");
  const [sentiment, setSentiment] = useState("Neutral");

  async function refreshStatus() {
    try {
      const s = await api.modelStatus();
      setStatus(s);
    } catch {
      setStatus(null);
    }
  }

  async function train() {
    setTraining(true);
    try {
      const r = await api.trainModel();
      setStatus({ ...status, trained: true, test_metrics: r.test_metrics, baseline: r.baseline, feature_importance: r.feature_importance, trained_at: r.trained_at, model: r.model, label_quality: r.label_quality, status: r.status });
      toast(`Model trained — test macro F1 ${r.test_metrics?.macro_f1}.`, true);
    } catch (e) {
      toast(`Training failed: ${(e as Error).message}`, false);
    } finally {
      setTraining(false);
    }
  }

  async function runPredict() {
    try {
      const body: Record<string, unknown> = {
        rsi_14: Number(rsi), pe_ratio: Number(pe), volume: Number(volume),
        open_close_move: Number(move), macd_signal: macd, news_sentiment: sentiment,
      };
      const p = await api.predict(body);
      setPrediction(p);
    } catch (e) {
      toast(`Predict failed: ${(e as Error).message}`, false);
      setPrediction(null);
    }
  }

  const tone = (v: number | null | undefined): "pos" | "neg" | undefined =>
    v == null ? undefined : v > 0 ? "pos" : v < 0 ? "neg" : undefined;

  return (
    <div>
      <div className="row" style={{ marginBottom: 14 }}>
        <button onClick={train} disabled={training || status?.trained}>{training ? "Training…" : status?.trained ? "Trained ✓ (re-train)" : "Train model"}</button>
        <button className="ghost" onClick={refreshStatus}>Refresh status</button>
        {status?.trained ? <span className="badge ok">trained</span> : <span className="badge warn">not trained</span>}
        {status?.trained_at ? <span className="muted small">{new Date(status.trained_at).toLocaleString()}</span> : null}
      </div>

      {!status?.trained && (
        <div className="banner">No trained model yet. Click “Train model” to run the chronological logistic-regression fit and log it to MLflow. Prediction is disabled until a model exists.</div>
      )}

      {status?.trained && status.test_metrics ? (
        <div className="grid" style={{ marginBottom: 14 }}>
          <Kpi label="Test accuracy" value={num((status.test_metrics as Record<string, number>).accuracy)} tone={tone((status.test_metrics as Record<string, number>).accuracy)} />
          <Kpi label="Test macro F1" value={num((status.test_metrics as Record<string, number>).macro_f1)} />
          <Kpi label="Weighted F1" value={num((status.test_metrics as Record<string, number>).weighted_f1)} />
          <Kpi label="Baseline macro F1" value={num((status.baseline?.test_metrics as Record<string, number>)?.macro_f1)} sub="majority class" />
        </div>
      ) : null}

      {status?.trained && status.label_quality ? (
        <div className="banner" style={{ borderLeftColor: "var(--warn)" }}>
          <strong>Label caveat.</strong> {status.label_quality}
        </div>
      ) : null}

      <div className="card" style={{ marginTop: 14, marginBottom: 0 }}>
        <h2>Classify a market snapshot</h2>
        <div className="row">
          <div className="field"><label>RSI-14</label><input value={rsi} onChange={(e) => setRsi(e.target.value)} inputMode="decimal" /></div>
          <div className="field"><label>P/E</label><input value={pe} onChange={(e) => setPe(e.target.value)} inputMode="decimal" /></div>
          <div className="field"><label>Volume</label><input value={volume} onChange={(e) => setVolume(e.target.value)} inputMode="numeric" /></div>
          <div className="field"><label>Open→Close move</label><input value={move} onChange={(e) => setMove(e.target.value)} inputMode="decimal" /></div>
          <div className="field"><label>MACD</label><select value={macd} onChange={(e) => setMacd(e.target.value)}><option>Buy</option><option>Hold</option><option>Sell</option></select></div>
          <div className="field"><label>Sentiment</label><select value={sentiment} onChange={(e) => setSentiment(e.target.value)}><option>Negative</option><option>Neutral</option><option>Positive</option></select></div>
        </div>
        <div className="row">
          <button onClick={runPredict} disabled={!status?.trained}>{status?.trained ? "Predict" : "Train first"}</button>
        </div>

        {prediction ? (
          <div className="card" style={{ marginTop: 14, background: "var(--panel-2)" }}>
            <div className="row">
              <span style={{ fontSize: "1.4rem", fontWeight: 700 }} className={prediction.prediction === "SELL" ? "neg" : prediction.prediction === "BUY" ? "pos" : ""}>{prediction.prediction}</span>
              <span className="chips">
                {Object.entries(prediction.probabilities).map(([k, v]) => (
                  <span className="chip" key={k}>{k} {Math.round(v * 100)}%</span>
                ))}
              </span>
            </div>
            <ul className="plain small" style={{ color: "var(--muted)", lineHeight: 1.6, paddingLeft: 18, marginTop: 10 }}>
              {prediction.explanation.map((line, i) => (<li key={i}>{line}</li>))}
            </ul>
          </div>
        ) : null}
      </div>
    </div>
  );
}
