import type {
  HealthResponse,
  PortfolioAnalysis,
  PortfolioSeries,
  MarketAnalysis,
  RiskResult,
  ModelStatus,
  ModelTrainResult,
  Prediction,
  DatasetsResponse,
  CsvPreview,
} from "./types";

async function getJSON<T>(url: string): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) {
    let detail = `HTTP ${r.status}`;
    try {
      const body = await r.json();
      detail = body.detail ?? JSON.stringify(body);
    } catch {
      /* not json */
    }
    throw new Error(`${url} → ${detail}`);
  }
  return r.json() as Promise<T>;
}

export const api = {
  health: () => getJSON<HealthResponse>("/health"),
  portfolio: (capital = 1_000_000) =>
    getJSON<PortfolioAnalysis>(`/api/portfolio/analysis?capital=${capital}`),
  portfolioSeries: () => getJSON<PortfolioSeries>("/api/portfolio/series"),
  market: () => getJSON<MarketAnalysis>("/api/market/analysis"),
  riskAssess: (body: Record<string, unknown>) =>
    fetch("/api/risk/assess", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    }).then(async (r) => {
      if (!r.ok) throw new Error(`risk/assess → HTTP ${r.status}`);
      return r.json() as Promise<RiskResult>;
    }),
  riskCategories: () =>
    fetch("/api/risk/categories").then((r) => r.json() as Promise<{ categories: string[] }>),
  modelStatus: () => getJSON<ModelStatus>("/api/model"),
  trainModel: () =>
    fetch("/api/model/train", { method: "POST" }).then(async (r) => {
      if (!r.ok) {
        let detail = `HTTP ${r.status}`;
        try {
          detail = (await r.json()).detail ?? detail;
        } catch {
          /* ignore */
        }
        throw new Error(detail);
      }
      return r.json() as Promise<ModelTrainResult>;
    }),
  predict: (features: Record<string, unknown>) =>
    fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(features),
    }).then(async (r) => {
      if (!r.ok) {
        let detail = `HTTP ${r.status}`;
        try {
          detail = (await r.json()).detail ?? detail;
        } catch {
          /* ignore */
        }
        throw new Error(detail);
      }
      return r.json() as Promise<Prediction>;
    }),
  datasets: () => getJSON<DatasetsResponse>("/api/datasets"),
  preview: (bucket: string, filename: string, limit = 50) =>
    getJSON<CsvPreview>(`/api/preview/${bucket}/${encodeURIComponent(filename)}?limit=${limit}`),
  downloadUrl: (bucket: string, filename: string) =>
    `/api/datasets/${bucket}/${filename}`,
};
