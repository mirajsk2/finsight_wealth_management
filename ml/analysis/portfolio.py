"""Portfolio performance analytics.

All figures are computed from the supplied historical price series and are
*descriptive*, not forward-looking. The equal-weight portfolio is a heuristic
benchmark built from the eight supplied equities; it does not represent any
real investor's holdings.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252
RISK_FREE_RATE = 0.0  # descriptive Sharpe with a 0% risk-free assumption


def _series_stats(prices: pd.Series, period_days: int) -> dict:
    """Return performance/volatility stats for a single price series."""
    clean = prices.astype(float).dropna()
    if clean.empty:
        return {}
    total_return = float(clean.iloc[-1] / clean.iloc[0] - 1)
    daily = clean.pct_change().fillna(0.0)
    annualized_vol = float(daily.std(ddof=0) * np.sqrt(TRADING_DAYS))
    years = max(period_days, 1) / TRADING_DAYS
    annualized_return = float((1 + total_return) ** (1 / years) - 1) if total_return > -1 else -1.0
    cummax = clean.cummax()
    drawdown = (clean - cummax) / cummax
    max_dd = float(drawdown.min())
    sharpe = (annualized_return - RISK_FREE_RATE) / annualized_vol if annualized_vol > 0 else 0.0
    return {
        "start_price": float(clean.iloc[0]),
        "end_price": float(clean.iloc[-1]),
        "total_return": round(total_return, 4),
        "annualized_return": round(annualized_return, 4),
        "annualized_volatility": round(annualized_vol, 4),
        "sharpe_ratio": round(sharpe, 3),
        "max_drawdown": round(max_dd, 4),
    }


def portfolio_analysis(
    prices: pd.DataFrame,
    capital: float = 1_000_000.0,
) -> dict:
    """Analyse an equal-weight portfolio of the supplied equities.

    `prices` must contain a `date` column plus one column per instrument.
    Columns whose name starts with ``market_`` are treated as a benchmark
    (index) and excluded from the equal-weight portfolio.
    """
    df = prices.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    period_days = int(len(df))
    instruments = [c for c in df.columns if c != "date"]
    benchmark_cols = [c for c in instruments if str(c).lower().startswith("market_")]
    stock_cols = [c for c in instruments if c not in benchmark_cols]

    close = df[stock_cols].astype(float)
    daily_rets = close.pct_change().fillna(0.0)

    per_asset = {t: _series_stats(df[t], period_days) for t in stock_cols}

    # Equal-weight portfolio: daily return is the mean of single-asset returns.
    port_daily = daily_rets.mean(axis=1)
    port_level = (1 + port_daily).cumprod()
    port_total_return = float(port_level.iloc[-1] - 1)
    port_annualized_vol = float(port_daily.std(ddof=0) * np.sqrt(TRADING_DAYS))
    years = max(period_days, 1) / TRADING_DAYS
    port_annualized_return = float((1 + port_total_return) ** (1 / years) - 1) if port_total_return > -1 else -1.0
    port_cummax = port_level.cummax()
    port_max_dd = float(((port_level - port_cummax) / port_cummax).min())
    port_sharpe = (port_annualized_return - RISK_FREE_RATE) / port_annualized_vol if port_annualized_vol > 0 else 0.0

    # Diversification: average pairwise correlation of daily returns and the
    # diversification ratio (portfolio vol / mean of individual vols). Lower
    # correlation and ratio < 1 indicate genuine diversification benefit.
    corr = daily_rets.corr()
    avg_corr = float(corr.values[np.triu_indices_from(corr.values, k=1)].mean())
    indiv_vols = daily_rets.std(ddof=0).to_numpy() * np.sqrt(TRADING_DAYS)
    diversification_ratio = float(port_annualized_vol / indiv_vols.mean()) if indiv_vols.mean() > 0 else float("nan")

    benchmark = _series_stats(df[benchmark_cols[0]], period_days) if benchmark_cols else {}

    pnl = capital * port_total_return
    return {
        "period_days": period_days,
        "date_range": [str(df["date"].iloc[0].date()), str(df["date"].iloc[-1].date())],
        "assumptions": {
            "weights": "equal-weight",
            "risk_free_rate": RISK_FREE_RATE,
            "capital_inr": capital,
            "note": "Descriptive analysis of supplied historical prices; not financial advice.",
        },
        "portfolio": {
            "total_return": round(port_total_return, 4),
            "annualized_return": round(port_annualized_return, 4),
            "annualized_volatility": round(port_annualized_vol, 4),
            "sharpe_ratio": round(port_sharpe, 3),
            "max_drawdown": round(port_max_dd, 4),
            "pnl_inr": round(pnl, 2),
            "diversification": {
                "avg_pairwise_correlation": round(avg_corr, 3),
                "diversification_ratio": round(diversification_ratio, 3),
            },
        },
        "assets": per_asset,
        "benchmark": benchmark,
    }


def cumulative_series(prices: pd.DataFrame) -> dict:
    """Normalized cumulative return (start = 1.0) per ticker, the equal-weight
    portfolio, and the benchmark index. Used by the dashboard's return chart."""
    df = prices.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    instruments = [c for c in df.columns if c != "date"]
    benchmark_cols = [c for c in instruments if str(c).lower().startswith("market_")]
    stock_cols = [c for c in instruments if c not in benchmark_cols]

    def norm(col: str) -> list[float]:
        s = df[col].astype(float)
        return [round(float(x / s.iloc[0]), 4) for x in s]

    port_daily = df[stock_cols].astype(float).pct_change().fillna(0.0).mean(axis=1)
    port_cum = (1 + port_daily).cumprod()
    bench_cum = norm(benchmark_cols[0]) if benchmark_cols else []

    return {
        "dates": [str(d.date()) for d in df["date"]],
        "portfolio": [round(float(x), 4) for x in port_cum],
        "benchmark": bench_cum,
        "benchmark_name": benchmark_cols[0] if benchmark_cols else None,
        "assets": {t: norm(t) for t in stock_cols},
    }
