# Data dictionary

## Market signals (`finsight_market_signals.csv`)

| Field | Meaning | Treatment |
|---|---|---|
| signal_id | Source row identifier | Require uniqueness; retain raw value |
| ticker | Instrument symbol | Categorical; preserve exact source |
| date | Observation date | Parse ISO date; sort chronologically |
| open_price, close_price | Prices | Numeric and positive; large moves flagged for review |
| volume | Trading volume | Numeric, nonnegative |
| rsi_14 | Supplied RSI indicator | Numeric; expected [0,100] |
| macd_signal | Supplied categorical MACD label | Preserve source categories and audit spelling |
| pe_ratio | Supplied P/E | Numeric; investigate nonpositive/missing values |
| sector | Supplied sector label | Not trusted as authoritative: observed conflicts per ticker |
| news_sentiment | Supplied sentiment category | Preserve categories; provenance unknown |
| recommended_action | BUY/HOLD/SELL historical target | Potentially imperfect label; not a future outcome |

## Portfolio prices (`finsight_portfolio_data.csv`)

`date`, eight named share-price columns, and `market_nifty50`. Each price is a historical observation, not a user's position or guaranteed current quote. Adjustment/dividend status and vendor provenance are unspecified. Engineered daily returns use adjacent chronological rows; cumulative return is relative to first supplied observation; SMA20 is a trailing 20-observation mean.

## Risk profiles (`finsight_risk_profiles (1).csv`)

`profile_id`, risk appetite, investment horizon in years, capital INR, lower/upper equity percentages, expected return percentage, and maximum drawdown percentage. Four records are example profiles, not a representative training sample. Expected returns are assumptions. Profile 4 upper equity limit 110% violates a 100% total portfolio and is retained as invalid pending review.
