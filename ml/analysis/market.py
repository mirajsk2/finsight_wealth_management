"""Market-signal analytics: descriptive summaries of the supplied indicators."""

from __future__ import annotations

import pandas as pd


def _value_counts(series: pd.Series, top: int | None = None) -> dict:
    vc = series.value_counts(dropna=False)
    if top:
        vc = vc.head(top)
    return {str(k): int(v) for k, v in vc.items()}


def market_analysis(signals: pd.DataFrame) -> dict:
    """Summarise indicator distributions and label counts for market signals."""
    df = signals.copy()
    df["date"] = pd.to_datetime(df["date"])
    numeric_cols = [c for c in ("open_price", "close_price", "volume", "rsi_14", "pe_ratio") if c in df.columns]
    for c in numeric_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce")

    rsi = df["rsi_14"].dropna() if "rsi_14" in df.columns else pd.Series(dtype=float)
    rsi_buckets = {
        "oversold_lt30": int((rsi < 30).sum()),
        "neutral_30_70": int(((rsi >= 30) & (rsi <= 70)).sum()),
        "overbought_gt70": int((rsi > 70).sum()),
    }
    pe = df["pe_ratio"].dropna() if "pe_ratio" in df.columns else pd.Series(dtype=float)

    # Ticker-level sector consistency (flagged, not corrected).
    sector_conflicts = 0
    if "ticker" in df.columns and "sector" in df.columns:
        by_ticker = df.groupby("ticker")["sector"].nunique()
        sector_conflicts = int((by_ticker > 1).sum())

    return {
        "rows": int(len(df)),
        "date_range": [str(df["date"].min().date()), str(df["date"].max().date())],
        "tickers": int(df["ticker"].nunique()) if "ticker" in df.columns else None,
        "macd_signal": _value_counts(df["macd_signal"]) if "macd_signal" in df.columns else {},
        "sentiment": _value_counts(df["news_sentiment"]) if "news_sentiment" in df.columns else {},
        "recommended_action": _value_counts(df["recommended_action"]) if "recommended_action" in df.columns else {},
        "rsi": {
            "mean": round(float(rsi.mean()), 2) if len(rsi) else None,
            "min": float(rsi.min()) if len(rsi) else None,
            "max": float(rsi.max()) if len(rsi) else None,
            "buckets": rsi_buckets,
        },
        "pe_ratio": {
            "mean": round(float(pe.mean()), 2) if len(pe) else None,
            "min": float(pe.min()) if len(pe) else None,
            "max": float(pe.max()) if len(pe) else None,
        },
        "volume": {
            "mean": round(float(df["volume"].mean()), 1) if "volume" in df.columns else None,
            "max": float(df["volume"].max()) if "volume" in df.columns else None,
        },
        "sector_conflicts": sector_conflicts,
        "disclaimer": (
            "Descriptive summaries of supplied historical indicators. "
            "Sector mappings are unvalidated; recommendation labels are historical, not outcomes."
        ),
    }
