import pandas as pd


def process_prices(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["date"] = pd.to_datetime(result["date"], errors="raise")
    result = result.sort_values("date").reset_index(drop=True)
    for ticker in result.columns.drop("date"):
        result[f"{ticker}_daily_return"] = result[ticker].pct_change()
        result[f"{ticker}_cumulative_return"] = result[ticker] / result[ticker].iloc[0] - 1
        result[f"{ticker}_sma20"] = result[ticker].rolling(20, min_periods=20).mean()
    return result


def process_signals(frame: pd.DataFrame) -> pd.DataFrame:
    # Audit-first: retain every source row; no unsupported outlier deletion.
    result = frame.copy()
    result["date"] = pd.to_datetime(result["date"], errors="raise")
    return result.sort_values(["date", "ticker", "signal_id"]).reset_index(drop=True)
