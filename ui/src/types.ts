// Types matching the FastAPI responses (Phase 1).

export interface HealthResponse {
  status: string;
  environment: string;
  pipeline_artifacts_present: boolean;
  report_generated_at: string | null;
}

export interface PortfolioSeriesStats {
  start_price: number;
  end_price: number;
  total_return: number;
  annualized_return: number;
  annualized_volatility: number;
  sharpe_ratio: number;
  max_drawdown: number;
}

export interface PortfolioAnalysis {
  period_days: number;
  date_range: [string, string];
  assumptions: {
    weights: string;
    risk_free_rate: number;
    capital_inr: number;
    note: string;
  };
  portfolio: {
    total_return: number;
    annualized_return: number;
    annualized_volatility: number;
    sharpe_ratio: number;
    max_drawdown: number;
    pnl_inr: number;
    diversification: {
      avg_pairwise_correlation: number;
      diversification_ratio: number;
    };
  };
  assets: Record<string, PortfolioSeriesStats>;
  benchmark: PortfolioSeriesStats & { [k: string]: unknown };
}

export interface MarketAnalysis {
  rows: number;
  date_range: [string, string];
  tickers: number | null;
  macd_signal: Record<string, number>;
  sentiment: Record<string, number>;
  recommended_action: Record<string, number>;
  rsi: { mean: number | null; min: number | null; max: number | null; buckets: Record<string, number> };
  pe_ratio: { mean: number | null; min: number | null; max: number | null };
  volume: { mean: number | null; max: number | null };
  sector_conflicts: number;
  disclaimer: string;
}

export interface RiskResult {
  category: string;
  score: number;
  scores: { horizon: number; drawdown_tolerance: number; target_return: number };
  allocation_pct: Record<string, number> & {
    equity_bounds?: { min_pct: number; max_pct: number };
    bounds_applied?: boolean;
  };
  expected_return_range_pct: [number, number];
  max_drawdown_expectation_pct: number;
  disclaimer: string;
  insights?: string[];
}

export interface ModelStatus {
  trained: boolean;
  model?: string;
  trained_at?: string;
  test_metrics?: Record<string, unknown>;
  baseline?: Record<string, unknown>;
  feature_importance?: { feature: string; score: number }[];
  label_quality?: string;
  status?: string;
  input_fields?: string[];
  hint?: string;
}

export interface ModelTrainResult extends ModelStatus {
  split_rows?: Record<string, number>;
  val_metrics?: Record<string, unknown>;
  mlflow?: Record<string, unknown>;
}

export interface Prediction {
  prediction: string;
  probabilities: Record<string, number>;
  inputs: Record<string, unknown>;
  top_model_features: string[];
  explanation: string[];
  disclaimer: string;
}

export interface PortfolioSeries {
  dates: string[];
  portfolio: number[];
  benchmark: number[];
  benchmark_name: string | null;
  assets: Record<string, number[]>;
}

export interface DatasetFile {
  filename: string;
  rows: number;
  bytes: number;
  modified_at: string;
}

export interface DatasetsResponse {
  buckets: Record<string, DatasetFile[]>;
}

export interface CsvPreview {
  bucket: string;
  filename: string;
  columns: string[];
  rows_returned: number;
  rows: Record<string, string>[];
}
