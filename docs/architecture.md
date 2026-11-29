# FinSight architecture (target and current evidence)

```mermaid
flowchart LR
  A[Three supplied CSVs] --> B[Immutable raw copies]
  B --> C[Ingestion and schema validation]
  C --> D[Quality audit and quarantine review]
  D --> E[Feature engineering]
  E --> F[Processed files]
  F --> G[Analytics and chronological ML experiments]
  G --> H[Versioned model artifact and evaluation]
  H --> I[FastAPI service]
  J[React TypeScript UI] <--> I
  I <--> K[(MySQL 8.4 InnoDB)]
  L[Docker Compose / CI] --> I
  L --> J
  L --> K
```

```mermaid
flowchart TD
  A[CSV source] --> B[Schema/type validation]
  B --> C{Quality checks}
  C -->|structurally valid| D[Validated copy; findings retained]
  C -->|invalid record| E[Quarantine with reason; manual review]
  D --> F[Chronological features]
  F --> G[Train / validation / final test by date]
  G --> H[Majority and logistic-regression baselines]
  H --> I[Macro F1 and class metrics]
  I --> J[Model card and serving gate]
```

## Layer responsibilities and communication

The raw source files are the immutable provenance layer. A reproducible pipeline validates schemas, dates and ranges, writes row-level findings and creates processed files. Analytics operate separately on 2025 price history and 2023–24 market signals; no join by row order is allowed. The market model target is the supplied `recommended_action`, and its task is historical label classification only. Model artifacts are serialized with preprocessing and version metadata. FastAPI will expose authenticated REST endpoints and use SQLAlchemy/PyMySQL to access MySQL 8.4; React calls those endpoints over HTTP. Docker Compose will provide frontend, API and health-checked MySQL. CI will lint/test/build and validate Docker before any deployment job.

## Model and serving workflow

```mermaid
flowchart LR
  A[Validated market rows] --> B[Date-grouped split]
  B --> C[Majority baseline]
  B --> D[Logistic Regression pipeline]
  D --> E[Validation: macro F1 + per-class]
  E --> F[Freeze config]
  F --> G[Untouched latest-period test]
  G --> H[Model card / gate]
  H --> I[FastAPI inference]
```

## Evaluation protocol

Chronological partitioning by distinct date keeps same-day ticker observations together. Train precedes validation, which precedes a final untouched test. Repeated ticker/date records are investigated and remain grouped together until an explicit inclusion rule is approved. Compare a majority predictor and regularized logistic regression using accuracy, per-class precision/recall/F1, macro/weighted F1, balanced accuracy, and a confusion matrix. Probabilities require calibration evaluation. Do not claim forward prediction from recommendation labels.

## Database ER sketch (target)

```mermaid
erDiagram
  USERS ||--o{ PORTFOLIOS : owns
  USERS ||--o| INVESTOR_PROFILES : has
  USERS ||--o{ PREDICTIONS : requests
  USERS ||--o{ RISK_ASSESSMENTS : receives
  PORTFOLIOS ||--o{ PORTFOLIO_HOLDINGS : contains
  PORTFOLIOS ||--o{ TRANSACTIONS : records
  MARKET_PRICES }o--|| TICKERS : observes
  MARKET_SIGNALS }o--|| TICKERS : describes
  MODEL_VERSIONS ||--o{ PREDICTIONS : serves
  USERS ||--o{ AUDIT_LOGS : generates
```

Implementation status: diagrams and data pipeline are Week 1 artifacts. API, database, auth, model serving and deployment are target architecture only and must not be represented as implemented yet.
