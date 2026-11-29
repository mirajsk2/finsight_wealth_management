import pandas as pd

SCHEMAS = {
    "market_signals": ["signal_id", "ticker", "date", "open_price", "close_price", "volume", "rsi_14", "macd_signal", "pe_ratio", "sector", "news_sentiment", "recommended_action"],
    "portfolio_prices": ["date", "RELIANCE", "TCS", "HDFCBANK", "INFY", "ICICIBANK", "WIPRO", "BAJFINANCE", "HCLTECH", "market_nifty50"],
    "risk_profiles": ["profile_id", "risk_appetite", "investment_horizon_yrs", "capital_inr", "min_equity_pct", "max_equity_pct", "expected_return_pct", "max_drawdown_pct"],
}


def validate(name: str, frame: pd.DataFrame) -> dict:
    expected = SCHEMAS[name]
    report = {"rows": len(frame), "columns": len(frame.columns), "missing_columns": sorted(set(expected) - set(frame.columns)), "unexpected_columns": sorted(set(frame.columns) - set(expected)), "missing_cells": int(frame[expected].isna().sum().sum()) if set(expected).issubset(frame.columns) else None, "duplicate_complete_rows": int(frame.duplicated().sum())}
    if report["missing_columns"]:
        raise ValueError(f"{name}: missing columns {report['missing_columns']}")
    if name in {"market_signals", "portfolio_prices"}:
        frame["date"] = pd.to_datetime(frame["date"], errors="coerce")
        report["invalid_dates"] = int(frame["date"].isna().sum())
    if name == "market_signals":
        report["duplicate_signal_ids"] = int(frame["signal_id"].duplicated().sum())
        report["repeated_ticker_date_rows"] = int(frame.duplicated(["ticker", "date"], keep="first").sum())
        report["nonpositive_prices"] = int(((frame["open_price"] <= 0) | (frame["close_price"] <= 0)).sum())
        report["moves_over_30pct"] = int(((frame["close_price"] / frame["open_price"] - 1).abs() > .3).sum())
        report["rsi_out_of_range"] = int((~frame["rsi_14"].between(0, 100)).sum())
        report["sector_conflicts"] = int((frame.groupby("ticker")["sector"].nunique() > 1).sum())
    if name == "portfolio_prices":
        report["duplicate_dates"] = int(frame["date"].duplicated().sum())
        report["nonpositive_price_rows"] = int((frame[SCHEMAS[name][1:]] <= 0).any(axis=1).sum())
    if name == "risk_profiles":
        report["invalid_equity_bounds"] = frame.loc[(frame.min_equity_pct < 0) | (frame.max_equity_pct > 100) | (frame.min_equity_pct > frame.max_equity_pct), ["profile_id", "min_equity_pct", "max_equity_pct"]].to_dict("records")
    return report
