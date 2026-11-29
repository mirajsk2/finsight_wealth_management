# FinSight

FinSight is an AI/ML-assisted wealth analytics project built around the three supplied datasets. It treats supplied market recommendations as historical labels, not future outcomes or profitable trading advice. Portfolio price history is market data and does not represent customer holdings. No live prices are fabricated.

## Current milestone

**Phase 1 (analytics + ML + dashboard) is now implemented.** On top of the Week 1 data pipeline, the repo now includes: portfolio/market analytics, rule-based risk classification and asset allocation, a chronological scikit-learn BUY/HOLD/SELL model with MLflow tracking, a FastAPI service, and a React (Vite + TypeScript + Recharts) dashboard.

Week 1 foundation remains: repository structure, source review, architecture/evaluation documentation, and an executable local data-ingestion and quality-report pipeline. `npm run pipeline` runs the dependency-free Node pipeline that creates the auditable artifacts under `data/`.

## Supplied inputs

- `finsight_portfolio_data.csv`: historical prices, eight equities and NIFTY 50.
- `finsight_risk_profiles (1).csv`: four example investor profiles. The 110% upper equity bound is flagged for manual review and never silently corrected.
- `finsight_market_signals.csv`: historical indicator snapshots and recommendation labels. Repeated ticker/date keys, large price moves, and inconsistent sector mappings are retained and reported pending provenance review.

Raw source files stay at the project root, unchanged. Pipeline outputs are written under `data/`.

## Run the initial pipeline

Requirements: Node.js 20+ for the local runner. For Python pipeline and ML work, install Python 3.11+ and `pip install -r requirements.txt`.

```powershell
npm.cmd run pipeline
```

Python entry point after Python is available:

```powershell
python -m ml.pipelines.pipeline --input-dir . --output-dir data
```

Outputs include validated copies, processed market/price data, quarantine candidates (none are automatically excluded in the initial audit), and `data/reports/data_quality_report.md` plus machine-readable JSON.

## Run the API server

The API (`app/`) exposes pipeline artifacts and Phase 1 analytics/ML over HTTP. It uses FastAPI + uvicorn + pydantic-settings (plus scikit-learn, pandas and MLflow for Phase 1), all listed in `requirements.txt`. Install them into the venv: `pip install -r requirements.txt` (or just the three server packages if you only need the data API).

```bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000
# or, no activation needed on macOS/Linux: npm run api (uses .venv/bin/uvicorn)
```

- Interactive OpenAPI docs: http://localhost:8000/docs
- `GET /health` — liveness + pipeline artifact status
- `GET /api/report` / `GET /api/report.json` — latest data quality report
- `GET /api/datasets` — list CSV artifacts (buckets: `raw`, `validated`, `processed`, `quarantined`) with row counts
- `GET /api/datasets/{bucket}/{filename}` — download a CSV artifact
- `GET /api/preview/{bucket}/{filename}?limit=50` — first N rows as JSON
- `POST /api/pipeline/run` — re-run the Node pipeline (`node` on PATH required) and return the refreshed report

Server settings come from `.env` at the project root (see `.env.example`; currently `APP_ENV`, `API_HOST`, `API_PORT`). Run the pipeline once first so artifacts exist: `npm run pipeline`.

## Phase 1 — Analytics, ML & Insights

Python analytics/ML modules live under `ml/analysis` and `ml/models`, exposed through the FastAPI routers in `app/routers`.

- **Portfolio analysis** — `GET /api/portfolio/analysis?capital=1000000`: total/annualized return, volatility, Sharpe, max drawdown, P&L, and diversification (avg pairwise correlation + diversification ratio). `GET /api/portfolio/series` returns the cumulative-return time series for charting.
- **Market analysis** — `GET /api/market/analysis`: RSI/P‑E/volume summaries, MACD, sentiment and recommended-action distributions, and sector-conflict count.
- **Risk & allocation** — `POST /api/risk/assess`: classify an investor into Conservative / Moderate / Aggressive / Very Aggressive and return a suggested asset allocation (optionally clamped to equity bounds). `GET /api/risk/categories`, `GET /api/risk/profiles`.
- **ML model** — `GET /api/model` (status + metrics), `POST /api/model/train` (chronological logistic-regression fit with a majority baseline, metrics, feature importance, MLflow logging), and `POST /api/predict` (classify a market snapshot with a plain-language explanation).

Train the model once so predictions are available:

```bash
npm run train        # or: .venv/bin/python -m ml.models.training
```

Model artifacts are written to `ml/models/artifacts/` (`model.joblib`, `model_card.json`); MLflow runs go to `mlruns/`. The model classifies the *supplied historical label* only — it is not a forecast of future outcomes (see the model card's `label_quality` field).

### Frontend dashboard (React)

The dashboard is a React + TypeScript + Vite + Recharts app in `ui/`. It is built to `ui/dist` and served at `/` by the same FastAPI server (no separate server needed). A zero-build vanilla fallback lives in `app/static/` and is served only when `ui/dist` is absent.

```bash
npm run ui:build     # build the React app to ui/dist (served by FastAPI)
npm run ui:dev       # optional: Vite dev server on :5173, proxying /api to :8000
```

After `npm run api`, open http://localhost:8000 for the dashboard and http://localhost:8000/docs for the API.

## Architecture and research

See [docs/architecture.md](docs/architecture.md), [docs/research_review.md](docs/research_review.md), [docs/data_dictionary.md](docs/data_dictionary.md), and the Week 1 report at [docs/data_quality_report.md](docs/data_quality_report.md). Diagrams use Mermaid.

## Database direction

The eventual system uses MySQL 8.4 LTS exclusively, with InnoDB, SQLAlchemy, PyMySQL and Alembic. Never commit `.env`. The project currently has no database service or API; these are subsequent milestones, not completed features.

## Responsible use

This project is an analytical prototype, not financial advice. Expected returns in the sample risk file are assumptions. Market data adjustment status is unknown. The recommendation target may encode the supplied indicators, so label leakage and label quality must be investigated before any model is used. No user holdings or live quotes are provided by the supplied files.
