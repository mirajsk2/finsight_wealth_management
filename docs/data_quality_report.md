# Initial Data Quality Report

Generated: 2026-11-29T11:47:07.505Z

Raw source CSVs are preserved unchanged in the project root and copied to data/raw/. No rows were silently dropped.

## Dataset summary

| Dataset | Rows | Columns | Missing cells | Date range |
|---|---:|---:|---:|---|
| Market signals | 900 | 12 | 0 | 2023-01-03 to 2024-12-31 |
| Portfolio prices | 180 | 10 | 0 | 2025-01-02 to 2025-09-10 |
| Risk profiles | 4 | 8 | 0 | static examples |

## Market-signal findings

- Repeated ticker/date keys: 33; duplicate complete rows: 0; duplicate signal IDs: 0.
- Absolute open-to-close changes above 30%: 629. This is an investigation threshold, not evidence of error.
- Invalid/nonpositive open or close prices: 0; RSI outside [0,100]: 0; negative volume: 0; nonpositive P/E: 0.
- MACD categories: Buy, Hold, Sell; sentiment categories: Negative, Neutral, Positive; invalid actions: 0; invalid ticker formats: 0.
- Tickers with multiple sector labels: 20. Sector mapping is not validated; do not use it as authoritative grouping.
- Supplied label counts: BUY 296, HOLD 466, SELL 138.
- The supplied indicators/labels may be related. Provenance and leakage must be assessed before modeling; these records do not label future outcomes.

## Other findings

- Portfolio price series: 0 duplicate dates, 0 rows containing nonpositive instrument values; adjustment status is unknown.
- Risk profiles with invalid bounds: 1. The 110% maximum for profile 4 is retained and flagged for manual review. Four profiles cannot support supervised risk classification.

## Processing decisions

- Preserved every raw CSV; no source file modified.
- No market rows removed: price moves, duplicate ticker/date keys, and sector conflicts require provenance investigation.
- Model input is a historical recommendation label; no future return labels are present.
- Risk profile with max_equity_pct=110 retained and flagged; no silent correction.

## Output files

- Validated source-preserving copies: data/validated/
- Price returns, cumulative return and trailing 20-row SMA: data/processed/portfolio_features.csv
- Market modeling candidate (no filtering applied): data/processed/market_signals.csv
- Machine-readable audit: data/reports/data_quality_report.json

The Node runner validates structure and basic value rules. Python implementations are supplied separately but were not executed in this environment (no Python interpreter installed).
