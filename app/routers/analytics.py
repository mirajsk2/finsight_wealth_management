"""Analytics endpoints: portfolio performance and market-signal summaries."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app import services
from ml.analysis.market import market_analysis
from ml.analysis.portfolio import cumulative_series, portfolio_analysis

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/portfolio/series")
def get_portfolio_series() -> dict:
    """Normalized cumulative-return time series (start = 1.0) for charting:
    each equity, the equal-weight portfolio, and the benchmark index."""
    try:
        prices = services.portfolio_prices()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return cumulative_series(prices)


@router.get("/portfolio/analysis")
def get_portfolio_analysis(capital: float = Query(default=1_000_000.0, ge=0)) -> dict:
    """Returns, P&L, volatility, Sharpe and diversification for the equal-weight
    portfolio built from the supplied equities. `capital` (INR) drives P&L."""
    try:
        prices = services.portfolio_prices()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return portfolio_analysis(prices, capital=capital)


@router.get("/market/analysis")
def get_market_analysis() -> dict:
    """Descriptive summaries of RSI, MACD, P/E, volume, sentiment and label counts."""
    try:
        signals = services.market_signals()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return market_analysis(signals)
